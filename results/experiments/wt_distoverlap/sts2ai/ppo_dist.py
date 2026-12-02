# -*- coding: utf-8 -*-
"""Two-machine PPO: the learner runs an unmodified trainer (ppo_fast v1 or ppo_fast2 v2) whose worker slots
are local workers 0..L-1 plus R remote slots L..L+R-1 served by dist_actor on another machine.

Off by default: nothing changes unless the trainer is started through this module
(python -m sts2ai.ppo_dist [dist options] -- [trainer options]); trainer files on disk are not modified.

The trainer's main() runs as is (log rows, checkpoints, GAE in the workers, PPO update, evaluation). Two
module attributes are swapped in this process before main() runs:
  * the worker function (ppo_fast.worker_main / ppo_fast2.worker_main2): slots < L run the original worker
    (its pipe is wrapped to timestamp replies); slots >= L run a relay that forwards the slot's rollout /
    evaluate message to the link thread and answers with the remote result: rollout rows are decoded straight
    into the trainer's shared-memory rollout rows, so the trainer sees exactly what a local worker produces.
  * the trainer's inference server class: same server, plus the link (TCP listener) once the net exists, and
    (with --roll_total) the batch-total stop rule extended to remote decisions (FlexStop).

Per iteration the link sends the current weights (policy + privileged critic / aux heads when present; exact
fp32, xor-delta vs the previous version on this connection, byte shuffle, zlib) and the current curriculum /
character CDFs; the remote actor collects with its own GPU inference server and the same trainer worker code
(ppo.Restarts replay restarts, character + ascension curriculum sampling, --obs_rules, --engine_timeout,
abnormal-episode infos) and streams one packed frame per worker. Every transition of an update was generated
by the weights of that iteration (on-policy, as a single machine).

--roll_total 1: the batch is (L+R)*T decisions over both machines. The actor reports its sampled-decision
count every 50 ms; the learner raises the trainer's stop flag when local + remote reaches the total, and stops
the remote a little earlier (by the local decisions expected during the remote upload tail, measured on the
previous iteration) so that the upload overlaps local collection. Without a usable remote (absent, dropped,
late) the total is L*T and the update uses the local data only.

Failure handling: a missing / disconnected remote, or one still not done --grace s after the last local worker
(--timeout s after dispatch), answers its slots with empty rollouts; late frames are discarded by their tag.
Evaluation is sent to the remote when it is connected (slot w gets the eval seeds of slot w of a single-machine
L+R run); slots the remote cannot answer are evaluated locally in the relay process.

--overlap 1 (a trainer option, ppo_fast2 only; off by default): the trainer collects rollout k+1 in a thread while
update k runs, inference on a serving copy of the modules refreshed only between rollouts (ppo_fast2.Overlap.sync).
Here the serving copy is what the server and the link were given, so the remote's weights are the serving weights
too. The only change in this module: at every Overlap.sync the serving state is copied to host arrays in the
trainer's main thread (Link.snapshot), and a dispatch encodes that snapshot instead of reading the GPU tensors from
the controller thread (a device->host copy there would queue behind the update's kernels on the default stream and
hold the remote's weight push until the update ends). The push for rollout k+1 therefore leaves while update k runs,
with the weights after update k-1, the same weights the local slots use. No rollout is in flight across a
checkpoint, an eval point or a stop (trainer rule); remote drop / late / absent handling is unchanged.

Usage (learner):  python -m sts2ai.ppo_dist --remote_procs R --bind <bind ip> --peer <ip> --trainer v2 \
                      -- <trainer args incl. --procs L>
"""

import argparse
import importlib
import json
import multiprocessing as mp
import os
import queue
import secrets
import socket
import sys
import threading
import time
from multiprocessing.connection import wait

import numpy as np
import torch

from sts2ai import dist_proto as D


class _G:
    pass


G = _G()
G.link = None
G.flex = None


class _TimedConn:
    """Local worker pipe: records when the worker answers (local rollout time / end of local collection)."""

    def __init__(self, c, fin, w):
        self.c, self.fin, self.w = c, fin, w

    def recv(self):
        return self.c.recv()

    def send(self, x):
        self.fin[self.w] = time.time()
        self.c.send(x)


def _worker_entry(w, conn, iconn, shm, *wargs):
    if w < G.L:
        return G.orig_worker(w, _TimedConn(conn, G.fin, w), iconn, shm, *wargs)
    return _relay_main(w, conn, iconn, G.relay_child[w - G.L], shm, wargs)


def _eval_payload(pl):
    """Trainer eval payload (seeds list, or (seeds, asc, char) in v2) -> JSON-able."""
    if isinstance(pl, tuple):
        return [list(pl[0]), int(pl[1]), pl[2]]
    return list(pl)


class _LocalEval:
    """Fallback evaluation of a remote slot inside its relay process (same wid, seeds and inference server
    rows as the slot's worker would use). The engine is closed after every call."""

    def __init__(self, w, iconn, shm, wargs):
        self.w, self.iconn, self.shm, self.wargs = w, iconn, shm, wargs
        self.actor = None

    def run(self, pl):
        act_cap, reuse, asc_levels, eval_asc = self.wargs[:4]
        if self.actor is None:
            if G.v2:
                a = G.mod.RemoteActor2(
                    self.w, act_cap, reuse, asc_levels, eval_asc, self.shm, self.iconn
                )
                chars = self.wargs[4] if len(self.wargs) > 4 else None
                if chars is not None:
                    a.setup_chars(*chars)
                a.aux = getattr(self.shm, "res_aux", None) is not None
                if getattr(self.shm, "eng_timeout", 0):
                    a.env.timeout = self.shm.eng_timeout
            else:
                a = G.PF.RemoteActor(
                    self.w, act_cap, reuse, asc_levels, eval_asc, self.shm, self.iconn
                )
            self.actor = a
        a = self.actor
        try:
            if isinstance(pl, tuple):
                seeds, asc, ch = pl
                a.eval_asc = asc
                if ch is not None:
                    a.eval_char = ch
            else:
                seeds = pl
            return a.evaluate(seeds)
        finally:
            a.env.close()
            a.state = None


def _relay_main(w, conn, iconn, rp, shm, wargs):
    torch.set_num_threads(1)
    os.nice(19)
    act_cap, reuse, asc_levels, eval_asc = wargs[:4]
    chars = wargs[4] if len(wargs) > 4 else None
    info = {
        "act_cap": act_cap,
        "reuse": reuse,
        "asc_levels": list(asc_levels),
        "eval_asc": eval_asc,
        "chars": [list(chars[0]), [list(lv) for lv in chars[2]]]
        if chars is not None
        else None,
    }
    rp.send(("args", w, info))
    spec = {k: (tuple(s), np.dtype(dt)) for k, (s, dt) in G.PF.OBS_SPEC.items()}
    rows = {k: shm.roll[k][w] for k in spec}
    T = next(iter(rows.values())).shape[0]
    small_dt = dict(D.SMALL_DT, **(D.AUX_DT if G.aux else {}))
    empty = {k: np.zeros(0, dt) for k, dt in small_dt.items()}
    local = _LocalEval(w, iconn, shm, wargs)
    while True:
        try:
            msg = conn.recv()
        except EOFError:
            return
        if msg[0] == "stop":
            rp.send(("stop", w))
            return
        if msg[0] == "rollout":
            cur = None
            if (
                chars is not None
            ):  # the learner updated these shared CDFs before this rollout
                cur = {
                    "char_cdf": [float(x) for x in chars[1]],
                    "lvl_cdf": [[float(x) for x in c] for c in chars[3]],
                }
            rp.send(("rollout", w, msg[1], cur))
        else:
            rp.send(("evaluate", w, _eval_payload(msg[1])))
        rep = rp.recv()
        if rep[0] == "slot":
            payload = rp.recv_bytes()
            t0 = time.time()
            try:
                n, small, eps, vok = D.unpack_slot(
                    rep[1], payload, spec, T, rows, small_dt
                )
            except (
                Exception
            ) as e:  # malformed frame: this slot counts as a failed worker
                conn.send(("err", "remote slot decode: %r" % (e,)))
                rp.send(("ack", w, False, 0.0, 0))
                continue
            conn.send(("ok", (small, eps)))
            rp.send(("ack", w, vok, time.time() - t0, n))
        elif rep[0] == "empty":
            conn.send(("ok", (dict(empty), [])))
        elif rep[0] == "evalres":
            conn.send(("ok", rep[1]))
        elif rep[0] == "local":
            try:
                conn.send(("ok", local.run(msg[1])))
            except Exception as e:
                conn.send(("err", "local eval of remote slot: %r" % (e,)))
        else:
            conn.send(("err", rep[1]))


class FlexStop:
    """--roll_total stop rule over both machines. Local sampled decisions are counted in the inference server
    (as the trainer's gather does); remote ones arrive as progress counts. The trainer resets shm.stop to 0 at
    the start of every gather: a zero after a raised flag starts a new count."""

    def __init__(self, shm, L, R, T):
        self.flag, self.L, self.R, self.T = shm.stop, L, R, T
        self.lock = threading.Lock()
        self.local, self.done = 0, True
        self.rstate, self.rn, self.tag = "absent", 0, 0
        self.send = None  # tag whose STOP frame is still to be sent (sent outside the lock)
        self.t_prog = time.time()
        self.t0, self.t_rstop, self.tail = (
            time.time(),
            None,
            0.5,
        )  # tail: s from remote stop to its last frame

    def _flush(self):
        tag, self.send = self.send, None
        if tag is not None:
            G.link.send_stop(tag)

    def _sync(self):
        if self.flag[0] != 0:
            self.done = True
            if self.rstate == "running":  # the trainer's own local-count rule raised the flag
                self._stop_remote()
        elif self.done:
            self.local, self.done = 0, False

    def local_served(self, k):
        with self.lock:
            self._sync()
            if not self.done:
                self.local += k
                self._check()
        self._flush()

    def begin(self, tag, connected):
        with self.lock:
            self._sync()
            self.tag, self.rn, self.t0, self.t_rstop = tag, 0, time.time(), None
            self.t_prog = self.t0
            self.rstate = "running" if connected else "absent"
            if not self.done:
                self._check()
        self._flush()

    def progress(self, tag, n):
        with self.lock:
            if tag == self.tag and self.rstate in ("running", "stopped"):
                if int(n) > self.rn:
                    self.t_prog = time.time()
                self.rn = max(self.rn, int(n))
                self._sync()
                if not self.done:
                    self._check()
        self._flush()

    def final(self, tag, n, t_last):
        with self.lock:
            if tag != self.tag:
                return
            if self.t_rstop is not None and t_last is not None:
                self.tail = 0.5 * self.tail + 0.5 * max(t_last - self.t_rstop, 0.0)
            self.rstate, self.rn = "final", int(n)
            self._sync()
            if not self.done:
                self._check()
        self._flush()

    def lost(self, tag):
        with self.lock:
            if tag != self.tag:
                return
            self.rstate, self.rn = "lost", 0
            self._sync()
            if not self.done:
                self._check()
        self._flush()

    def _stop_remote(self):
        self.rstate, self.t_rstop = "stopped", time.time()
        self.send = self.tag

    def _check(self):
        if self.rstate == "running" and time.time() - self.t_prog > G.a.stall:
            self.rstate = "stalled"  # no remote progress for --stall s: the batch total falls back to L*T
            self.send = self.tag  # a slow-but-alive remote stops and delivers what it has
        on = self.rstate in ("running", "stopped", "final")
        tgt = (self.L + self.R) * self.T if on else self.L * self.T
        have = self.local + (self.rn if on else 0)
        if self.rstate == "running":
            el = max(time.time() - self.t0, 1e-3)
            hide = min(self.local / el * self.tail, 0.5 * self.L * self.T)
            if have >= tgt - hide:
                self._stop_remote()
        if have >= tgt:
            self.flag[0] = 1
            self.done = True

    def row(self):
        return {
            "local_n": self.local,
            "remote_n": self.rn,
            "rstate": self.rstate,
            "tail_s": round(self.tail, 3),
        }


def _hook_server(mod, name):
    base = getattr(mod, name)

    class DistServer(base):
        def __init__(self, net, dev, shm, *args):
            mods, sargs = {}, []
            for i, x in enumerate(args):
                if isinstance(x, torch.nn.Module):
                    mods["m%d" % i] = x
                    sargs.append(dict(D.module_ref(x), module="m%d" % i))
                elif x is None or isinstance(x, (str, int, float, bool)):
                    sargs.append(x)
                else:
                    raise SystemExit(
                        "ppo_dist: inference server argument %s is not supported"
                        % type(x).__name__
                    )
            shm.req["tg"][G.L :] = (
                G.tg_pad
            )  # idle remote rows look empty (keeps v2's token bucket small)
            super().__init__(net, dev, shm, *args)
            if getattr(shm, "stop", None) is not None:
                G.flex = FlexStop(shm, G.L, G.R, G.T_flex)
            G.link = Link(net, mods, shm, sargs)
            G.link.start()
            G.link.wait_connected(G.a.wait_remote)

        def serve(self, reqs):
            r = super().serve(reqs)
            if G.flex is not None:
                G.flex.local_served(sum(1 for q in reqs if not q[2]))
            return r

    DistServer.__name__ = base.__name__
    setattr(mod, name, DistServer)


def _hook_overlap(mod):
    """--overlap: every refresh of the serving copy (trainer main thread) also refreshes the host snapshot the link
    pushes to the remote."""
    sync0 = mod.Overlap.sync

    def sync(self):
        sync0(self)
        if G.link is not None:
            G.link.snapshot()

    mod.Overlap.sync = sync


class Link:
    """Listener + per-connection reader + controller thread (all in the learner process)."""

    def __init__(self, net, mods, shm, server_args):
        a = G.a
        self.net, self.mods, self.R, self.L = net, mods, G.R, G.L
        self.T = next(iter(shm.roll.values())).shape[
            1
        ]  # rows per worker (2T with --roll_total)
        self.rp = G.relay_parent
        self.rp_idx = {c: j for j, c in enumerate(self.rp)}
        wargs = [c.recv() for c in self.rp]
        assert all(m[0] == "args" for m in wargs)
        self.names = list(self._state())
        cli_root = os.environ.get("STS2_CLI_ROOT", "/sts2_ai/sts2-cli")
        self.engine = D.engine_hash(cli_root)
        rules = 0
        if G.v2:
            rules = int(importlib.import_module("sts2ai.obs2").RULES)
        self.config = {
            "proto": D.PROTO,
            "trainer": G.trainer,
            "offset": self.L,
            "procs": self.R,
            "T": self.T,
            "worker_args": wargs[0][2],
            "env": D.env_to_adopt(os.environ),
            "obs_spec": {
                k: [list(s), np.dtype(dt).str] for k, (s, dt) in G.PF.OBS_SPEC.items()
            },
            "wspec": D.weight_spec(
                {k: v.detach().cpu().numpy() for k, v in self._state().items()}
            ),
            "net_cfg": D.net_cfg(G.trainer, net),
            "server_args": server_args,
            "setup_args": G.setup_args,
            "rules": rules,
            "flex": G.flex is not None,
            "aux": bool(G.aux),
            "eng_timeout": float(getattr(shm, "eng_timeout", 0) or 0),
            "verify": int(a.verify),
        }
        self.events = queue.Queue()
        self.cur, self.cid, self.tag = None, 0, 0
        self.pend, self.prev = None, None
        self.connected = threading.Event()
        self.closing = False
        self.slock = threading.Lock()
        self.hs_active = 0
        self.vstat = {"ok": 0, "bad": 0}
        self.stale = 0
        self.snap = None  # --overlap: host copy of the serving state (names order), taken at Overlap.sync
        self.t_snap = 0.0
        self.log = open(a.dist_log, "a")
        self.lsock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.lsock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.lsock.bind((a.bind, a.port))
        self.lsock.listen(2)
        print(
            "DIST learner %s: %d local + %d remote slots, rows %d, flex %s, listening on %s:%d, peers %s"
            % (
                G.trainer,
                self.L,
                self.R,
                self.T,
                G.flex is not None,
                a.bind,
                a.port,
                sorted(G.peers),
            ),
            flush=True,
        )

    def _state(self):
        sd = {"net." + k: v for k, v in self.net.state_dict().items()}
        for name, m in self.mods.items():
            sd.update({name + "." + k: v for k, v in m.state_dict().items()})
        return sd

    @torch.no_grad()
    def snapshot(self):
        """--overlap: called in the trainer's main thread right after the serving copy was refreshed (nothing else
        writes it until the next sync, and no rollout is in flight then): the next dispatches send these arrays."""
        t0 = time.time()
        sd = self._state()
        self.snap = [sd[k].detach().cpu().numpy() for k in self.names]
        self.t_snap = time.time() - t0

    def start(self):
        threading.Thread(target=self._accept_loop, daemon=True).start()
        self.ctl = threading.Thread(target=self._control, daemon=True)
        self.ctl.start()

    def wait_connected(self, secs):
        if secs > 0 and not self.connected.wait(secs):
            print(
                "DIST no remote after %.0fs; starting with local workers only" % secs,
                flush=True,
            )

    def close(self):
        self.ctl.join(30)
        self.closing = True
        try:
            self.lsock.close()
        except OSError:
            pass
        self.log.close()

    def send_stop(self, tag):
        c = self.cur
        if c is None:
            return
        try:
            with self.slock:
                D.send_frame(c["sock"], D.STOP, {"tag": tag}, deadline=time.time() + 5)
        except OSError:
            pass  # the reader thread reports the disconnect

    # ------------------------------------------------------------ connection setup

    def _accept_loop(self):
        while not self.closing:
            try:
                s, addr = self.lsock.accept()
            except OSError as e:
                if self.closing:
                    return
                print("DIST accept error: %r" % (e,), flush=True)
                time.sleep(0.5)
                continue
            if addr[0] not in G.peers or self.hs_active >= 1:
                print(
                    "DIST connection from %s:%d refused (%s)"
                    % (
                        addr[0],
                        addr[1],
                        "peer not allowed"
                        if addr[0] not in G.peers
                        else "handshake in progress",
                    ),
                    flush=True,
                )
                s.close()
                continue
            print("DIST incoming connection from %s:%d" % addr, flush=True)
            self.hs_active += 1
            threading.Thread(
                target=self._handshake, args=(s, addr), daemon=True
            ).start()

    def _handshake(self, s, addr):
        try:
            s.settimeout(15)
            D.tune(s)
            nonce = secrets.token_hex(16)
            D.send_frame(s, D.CHAL, {"proto": D.PROTO, "nonce": nonce})
            _, h, _, _, _ = D.recv_frame(s, D.HANDSHAKE_HDR, 0, {D.AUTH})
            if not D.mac_ok(G.token, nonce, "actor", h.get("mac")):
                raise D.ProtoError("bad token")
            rn = h.get("nonce")
            if not (isinstance(rn, str) and len(rn) == 32):
                raise D.ProtoError("bad nonce")
            why = None
            if h.get("proto") != D.PROTO:
                why = "protocol version %r != %r" % (h.get("proto"), D.PROTO)
            elif h.get("trainer") != G.trainer:
                why = "trainer %r != %r" % (h.get("trainer"), G.trainer)
            elif h.get("code") != G.code:
                why = "code hash mismatch: sync the sts2ai files listed in dist_proto.TRAINERS"
            elif h.get("procs") != self.R:
                why = "actor --procs %r != learner --remote_procs %d" % (
                    h.get("procs"),
                    self.R,
                )
            if why:
                D.send_frame(s, D.REFUSE, {"why": why})
                raise D.ProtoError(why)
            D.send_frame(
                s, D.CONFIG, dict(self.config, mac=D.mac(G.token, rn, "learner"))
            )
            s.settimeout(
                600
            )  # actor adopts env, imports the trainer, forks workers, captures CUDA graphs
            typ, h, _, _, _ = D.recv_frame(s, D.HANDSHAKE_HDR, 0, {D.READY, D.REFUSE})
            if typ == D.REFUSE:
                raise D.ProtoError("actor refused: %s" % h.get("why"))
            if h.get("engine") != self.engine:
                D.send_frame(
                    s,
                    D.REFUSE,
                    {"why": "engine build mismatch (STS2_CLI_ROOT dlls differ)"},
                )
                raise D.ProtoError("engine build mismatch")
            s.settimeout(None)
            self.events.put(("conn", s, addr))
        except Exception as e:
            print("DIST connection from %s rejected: %s" % (addr[0], e), flush=True)
            try:
                s.close()
            except OSError:
                pass
        finally:
            self.hs_active -= 1

    def _reader(self, s, cid):
        try:
            while True:
                typ, h, p, dt, nb = D.recv_frame(
                    s, types={D.SLOT, D.SLOTERR, D.EVALRES, D.DONE, D.REFUSE, D.PROG}
                )
                if typ == D.PROG:  # straight to the stop rule (no controller hop)
                    if G.flex is not None and isinstance(h.get("n"), int):
                        G.flex.progress(h.get("tag"), h["n"])
                    continue
                self.events.put(("frame", cid, typ, h, p, dt, nb, time.time()))
        except Exception as e:
            self.events.put(("disc", cid, repr(e)[:200]))

    # ------------------------------------------------------------ controller

    def _control(self):
        reqs, alive = {}, set(range(self.R))
        while alive:
            for c in wait([self.rp[j] for j in alive], timeout=0.02):
                j = self.rp_idx[c]
                try:
                    m = c.recv()
                except EOFError:
                    alive.discard(j)
                    continue
                if m[0] == "stop":
                    alive.discard(j)
                elif m[0] == "ack":
                    self._ack(m)
                else:
                    reqs[j] = m
            if reqs and len(reqs) == len(alive):
                self._dispatch(reqs)
                reqs = {}
            while True:
                try:
                    ev = self.events.get_nowait()
                except queue.Empty:
                    break
                self._event(ev)
            self._deadline()
        self._write_row()
        if self.cur is not None:
            try:
                with self.slock:
                    D.send_frame(self.cur["sock"], D.BYE, {}, deadline=time.time() + 5)
                self.cur["sock"].shutdown(socket.SHUT_RDWR)
                self.cur["sock"].close()
            except OSError:
                pass

    def _relay(self, j, *msg):
        self.rp[j].send(msg)

    def _dispatch(self, reqs):
        kinds = {m[0] for m in reqs.values()}
        if len(kinds) != 1 or len(reqs) != self.R:
            raise RuntimeError("relays out of step: %r" % (kinds,))
        kind = kinds.pop()
        if self.pend is not None:  # all slots answered but its DONE frame never came
            self._finish()
        self._write_row()
        self.tag += 1
        p = {
            "tag": self.tag,
            "kind": kind,
            "t_disp": time.time(),
            "wait": set(reqs),
            "status": "ok",
            "done": False,
            "n_ok": 0,
            "row": {
                "bytes_up": 0,
                "t_up_frames": 0.0,
                "n_remote": 0,
                "slots_ok": 0,
                "slot_errs": 0,
                "t_unpack_max": 0.0,
            },
        }
        if kind == "evaluate":
            p["seeds"] = {j: reqs[j][2] for j in reqs}
        self.pend = p
        if kind == "rollout" and G.flex is not None:
            G.flex.begin(self.tag, self.cur is not None)
        if self.cur is None:
            self._resolve_rest("absent")
            return
        t0 = time.time()
        arrs = self.snap if G.overlap else None
        if arrs is None:
            sd = self._state()
            arrs = [sd[k].detach().cpu().numpy() for k in self.names]
        raw, payload, desc = D.enc_weights(arrs, self.cur["prev"])
        t1 = time.time()
        hdr = {"tag": self.tag, "w": desc}
        if kind == "rollout":
            hdr["T"] = int(reqs[0][2])
            hdr["cur"] = reqs[0][3]
        else:
            hdr["seeds"] = [p["seeds"][j] for j in range(self.R)]
        try:
            with self.slock:
                nb = D.send_frame(
                    self.cur["sock"],
                    D.ROLL if kind == "rollout" else D.EVAL,
                    hdr,
                    [payload],
                    deadline=time.time() + G.a.send_timeout,
                )
        except OSError as e:
            self._drop("send failed: %r" % (e,))
            return
        self.cur["prev"] = raw
        p["row"].update(
            {
                "t_wenc": round(t1 - t0, 3),
                "t_wsend": round(time.time() - t1, 3),
                "bytes_down": nb,
                "w_delta": desc["delta"],
            }
        )
        if G.overlap:
            p["row"]["t_wsnap"] = round(self.t_snap, 3)

    def _ack(self, m):
        _, w, vok, tu, n = m
        if vok is not None:
            self.vstat["ok" if vok else "bad"] += 1
        p = self.pend if self.pend is not None else self.prev
        if p is not None:
            p["row"]["t_unpack_max"] = max(p["row"]["t_unpack_max"], round(tu, 4))

    def _event(self, ev):
        if ev[0] == "conn":
            _, s, addr = ev
            if self.cur is not None:
                self._drop("replaced by a new connection")
            self.cid += 1
            self.cur = {"sock": s, "cid": self.cid, "prev": None, "addr": addr[0]}
            threading.Thread(
                target=self._reader, args=(s, self.cid), daemon=True
            ).start()
            self.connected.set()
            print(
                "DIST remote %s connected (connection %d)" % (addr[0], self.cid),
                flush=True,
            )
            return
        if self.cur is None or ev[1] != self.cur["cid"]:
            return
        if ev[0] == "disc":
            self._drop(ev[2])
            return
        _, _, typ, h, payload, dt, nb, tr = ev
        if typ == D.REFUSE:
            self._drop("actor refused: %s" % h.get("why"))
            return
        p = self.pend
        if p is None or h.get("tag") != p["tag"]:
            self.stale += 1
            return
        if typ == D.DONE:
            st = h.get("stats") or {}
            p["row"].update(
                {k: v for k, v in st.items() if isinstance(v, (int, float))}
            )
            p["done"] = True
        else:
            j = h.get("slot")
            if j not in p["wait"]:
                self.stale += 1
                return
            p["wait"].discard(j)
            p["t_last"] = tr
            if (
                typ == D.SLOT
                and p["kind"] == "rollout"
                and isinstance(h.get("meta"), dict)
            ):
                self._relay(j, "slot", h["meta"])
                self.rp[j].send_bytes(payload)
                r = p["row"]
                r["bytes_up"] += nb
                r["t_up_frames"] += dt
                r["n_remote"] += int(h["meta"].get("n", 0))
                r["slots_ok"] += 1
                r["raw_up"] = r.get("raw_up", 0) + int(h["meta"].get("raw_bytes", 0))
                r["t_pack_max"] = max(
                    r.get("t_pack_max", 0.0), float(h["meta"].get("t_pack", 0.0))
                )
            elif (
                typ == D.EVALRES
                and p["kind"] == "evaluate"
                and self._eval_ok(p, j, h.get("res"))
            ):
                self._relay(j, "evalres", h["res"])
                p["row"]["slots_ok"] += 1
            elif (
                p["kind"] == "evaluate"
            ):  # remote worker failed this slot: evaluate it here instead
                self._relay(j, "local")
                p["row"]["slot_errs"] += 1
            else:
                err = str(h.get("err", "malformed remote reply"))[:300]
                self._relay(j, "err", "remote w%d: %s" % (self.L + j, err))
                p["row"]["slot_errs"] += 1
        if not p["wait"] and p["done"]:
            if p["kind"] == "rollout" and G.flex is not None:
                G.flex.final(p["tag"], p["row"]["n_remote"], p.get("t_last"))
            self._finish()

    @staticmethod
    def _eval_ok(p, j, res):
        sd = p["seeds"][j]
        seeds = sd[0] if sd and isinstance(sd[0], list) else sd
        return (
            isinstance(res, list)
            and all(isinstance(r, dict) for r in res)
            and [r.get("seed") for r in res] == seeds
        )

    def _deadline(self):
        p = self.pend
        if p is None or not p["wait"]:
            return
        now = time.time()
        if "t_local" not in p:
            f = G.fin[: self.L]
            if (f >= p["t_disp"]).all():
                p["t_local"] = float(f.max())
        if p["kind"] == "evaluate":  # remote may lag the local slots by max(--eval_grace, local eval time)
            lim = p["t_disp"] + G.a.eval_timeout
            if "t_local" in p:
                lim = min(lim, p["t_local"] + max(G.a.eval_grace, p["t_local"] - p["t_disp"]))
            if now > lim:
                self._resolve_rest("late")
            return
        lim = p["t_disp"] + G.a.timeout
        if "t_local" in p:
            lim = min(lim, p["t_local"] + G.a.grace)
        if now > lim:
            self._resolve_rest("late")

    def _resolve_rest(self, why):
        """Rollout slots the remote did not deliver: empty (the update uses what arrived; a slot's data is all or
        nothing). Eval slots: evaluated locally by the relay."""
        p = self.pend
        if p["kind"] == "rollout" and G.flex is not None and why != "absent":
            G.flex.lost(
                p["tag"]
            )  # also drops the remote's delivered part from the total: local covers L*T
        for j in sorted(p["wait"]):
            self._relay(j, "empty" if p["kind"] == "rollout" else "local")
        p["missing"] = len(p["wait"])
        p["wait"].clear()
        p["status"] = why
        self._finish()
        if why == "late" and self.cur is not None:  # unhealthy remote (frozen / overloaded): reconnect from scratch
            self._drop("late: remote did not deliver in time")

    def _finish(self):
        p = self.pend
        p["t_res"] = time.time()
        if p["kind"] == "rollout" and G.flex is not None:
            p["row"].update(G.flex.row())
        self.prev, self.pend = p, None

    def _drop(self, why):
        c = self.cur
        self.cur = None
        self.connected.clear()
        try:
            c["sock"].shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        c["sock"].close()
        print("DIST remote %s dropped: %s" % (c["addr"], why), flush=True)
        if self.pend is not None:
            if self.pend["wait"]:
                self._resolve_rest("disconnected")
            else:
                self._finish()

    def _write_row(self):
        """Timing row of the previous work item; written at the next dispatch so the learner's time between
        the end of collection and the next dispatch (PPO update + bookkeeping) can be included."""
        p, self.prev = self.prev, None
        if p is None:
            return
        now = time.time()
        f = G.fin[: self.L]
        t_local_end = float(f.max()) if (f >= p["t_disp"]).all() else None
        r = {
            "kind": p["kind"],
            "tag": p["tag"],
            "status": p["status"],
            "missing": p.get("missing", 0),
            "L": self.L,
            "R": self.R,
            "T": self.T,
        }
        if t_local_end is not None:
            r["t_local"] = round(t_local_end - p["t_disp"], 3)
        r["t_local_min"] = round(float(f.min()) - p["t_disp"], 3)
        if "t_last" in p:
            r["t_remote"] = round(p["t_last"] - p["t_disp"], 3)
        end = max(t_local_end or 0.0, p["t_res"])
        r["t_collect"] = round(end - p["t_disp"], 3)
        r["t_after"] = round(
            now - end, 3
        )  # learner update etc. until the next dispatch
        r.update(
            {
                k: (round(v, 4) if isinstance(v, float) else v)
                for k, v in p["row"].items()
            }
        )
        if G.overlap:
            r["overlap"] = 1
        r["verify"] = dict(self.vstat)
        r["stale_frames"] = self.stale
        self.log.write(json.dumps(r) + "\n")
        self.log.flush()
        if p["tag"] <= 3 or p["tag"] % 5 == 0 or p["status"] != "ok":
            print("DIST", json.dumps(r), flush=True)


def _set_procs(args, n):
    out, i = [], 0
    while i < len(args):
        x = args[i]
        if x == "--procs":
            out += ["--procs", str(n)]
            i += 2
            continue
        if x.startswith("--procs="):
            x = "--procs=%d" % n
        out.append(x)
        i += 1
    return out


def main():
    argv = sys.argv[1:]
    if "--" not in argv:
        raise SystemExit(
            "usage: python -m sts2ai.ppo_dist [dist options] -- [trainer options incl. --procs L]"
        )
    k = argv.index("--")
    ap = argparse.ArgumentParser(prog="ppo_dist")
    ap.add_argument(
        "--trainer", default="v2", help="v1 (sts2ai.ppo_fast) or v2 (sts2ai.ppo_fast2)"
    )
    ap.add_argument(
        "--remote_procs", type=int, required=True, help="workers run by dist_actor"
    )
    ap.add_argument(
        "--bind",
        required=True,
        help="listen address (local interface IP behind a port forward, or 127.0.0.1)",
    )
    ap.add_argument("--port", type=int, default=29500)
    ap.add_argument(
        "--peer",
        default="",
        help="comma list of source addresses allowed to connect, as seen by this "
        "socket (behind a port forward: the gateway address); 127.0.0.1 always allowed",
    )
    ap.add_argument("--token_file", default=D.TOKEN_FILE)
    ap.add_argument(
        "--grace",
        type=float,
        default=10.0,
        help="s to wait for the remote after local collection",
    )
    ap.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="max s from dispatch to wait for the remote",
    )
    ap.add_argument("--eval_timeout", type=float, default=7200.0)
    ap.add_argument("--eval_grace", type=float, default=300.0,
                    help="eval: s the remote may finish after the last local slot (at least the local eval time)")
    ap.add_argument("--stall", type=float, default=30.0,
                    help="--roll_total: s without remote progress before the batch total falls back to L*T")
    ap.add_argument("--send_timeout", type=float, default=30.0,
                    help="s allowed for sending one work item to the remote before the link is dropped")
    ap.add_argument(
        "--wait_remote",
        type=float,
        default=300.0,
        help="s to wait for the remote before iteration 1",
    )
    ap.add_argument(
        "--verify",
        type=int,
        default=0,
        help="1: sha256 check of every unpacked remote array",
    )
    ap.add_argument("--dist_log", default="", help="default <out>/dist_log.jsonl")
    a = ap.parse_args(argv[:k])
    targs = argv[k + 1 :]
    tp = argparse.ArgumentParser(add_help=False)
    tp.add_argument("--procs", type=int, required=True)
    tp.add_argument("--T", type=int, default=256)
    tp.add_argument("--out", default=".")
    tp.add_argument("--search_workers", type=int, default=0)
    tp.add_argument("--aux_coef", type=float, default=0.0)
    tp.add_argument("--overlap", type=int, default=0)
    ta, _ = tp.parse_known_args(targs)
    if ta.procs < 1 or a.remote_procs < 1:
        raise SystemExit("need --procs >= 1 and --remote_procs >= 1")
    if ta.search_workers:
        raise SystemExit("ppo_dist: --search_workers is not supported")
    if os.environ.get("STS2_ROLL_TRACE") == "1":
        raise SystemExit("ppo_dist: STS2_ROLL_TRACE is not supported")
    os.makedirs(ta.out, exist_ok=True)
    a.dist_log = a.dist_log or os.path.join(ta.out, "dist_log.jsonl")
    G.a, G.token = a, D.get_token(a.token_file)
    G.peers = {x for x in a.peer.split(",") if x} | {"127.0.0.1"}
    G.trainer = D.trainer_name(a.trainer)
    G.v2 = G.trainer == "sts2ai.ppo_fast2"
    G.L, G.R, G.T_flex, G.aux = ta.procs, a.remote_procs, ta.T, ta.aux_coef > 0
    G.overlap = bool(ta.overlap)
    if G.overlap and not G.v2:
        raise SystemExit("ppo_dist: --overlap needs --trainer v2")
    mod = importlib.import_module(G.trainer)
    G.mod = mod
    if G.overlap:
        _hook_overlap(mod)
    G.PF = importlib.import_module("sts2ai.ppo_fast")
    G.code = D.code_hash(G.trainer)
    G.tg_pad = D.resolve(D.TRAINERS[G.trainer]["tg_pad"])
    G.fin = G.PF._shared((G.L + G.R,), np.float64)
    ctx = mp.get_context("fork")
    pipes = [ctx.Pipe() for _ in range(G.R)]
    G.relay_parent = [p for p, _ in pipes]
    G.relay_child = [c for _, c in pipes]
    if G.v2:
        G.orig_worker = mod.worker_main2
        mod.worker_main2 = _worker_entry
    else:
        G.orig_worker = G.PF.worker_main
        G.PF.worker_main = _worker_entry
    _hook_server(mod, D.TRAINERS[G.trainer]["server"])
    G.setup_args = None
    setup = D.TRAINERS[G.trainer].get("setup")
    if setup:  # record the trainer's pre-fork setup call (v2 setup_extras) so the actor repeats it exactly
        orig = getattr(mod, setup)

        def recorded(*args):
            G.setup_args = [
                x if isinstance(x, (str, int, float, bool)) or x is None else bool(x)
                for x in args
            ]
            return orig(*args)

        setattr(mod, setup, recorded)
    sys.argv = [G.trainer] + _set_procs(targs, G.L + G.R)
    try:
        mod.main()
    finally:
        if G.link is not None:
            G.link.close()


if __name__ == "__main__":
    main()
