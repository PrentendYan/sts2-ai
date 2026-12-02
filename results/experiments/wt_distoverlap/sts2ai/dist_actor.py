# -*- coding: utf-8 -*-
"""Remote collector for ppo_dist: R ordinary trainer workers + a local GPU inference server, driven by the
learner over one TCP connection that this side opens (no listening socket here).

Startup: connect, mutual HMAC auth with the shared token file, send code hash; receive the learner's config,
copy its STS2_* / DOTNET_GC* environment (before ppo.py / env.py are imported, so STS2_RESTART_FRAC,
STS2_WIN_BONUS, STS2_COMPACT_STATE, STS2_CLI_ROOT, STS2_OBS_RULES, STS2_PRIVILEGED ... act exactly as on the
learner), import the same trainer module, repeat its pre-fork setup (obs_rules, setup_extras), check
observation spec, weight shapes and engine build, then fork the workers. Worker j runs the trainer's own worker
(ppo_fast2.worker_main2 / ppo_fast.worker_main) with wid = offset + j: training seeds, RNG seeds, restart store
and eval seed assignment are those of slot offset + j in a single-machine run with offset + R procs. The request
rows have the learner's full slot layout (offset + R rows) so the inference batch shape is the same.

Per work item: load the received weights (policy + critic / aux heads, exact) in place (CUDA graphs stay
valid), write the received curriculum / character CDFs into the workers' shared arrays, send the rollout /
evaluate message to every worker, serve inference until all answered. With --roll_total the sampled-decision
count is reported every 50 ms and a STOP frame raises the workers' stop flag. Each worker packs its own rollout
(dist_proto.pack_slot) in its process, and the frame is streamed to the learner by a sender thread. If the link
drops, the actor finishes the current item, reconnects (backoff) and keeps its workers; BYE stops it; a learner
with a different config makes it exit with code 3 (restart it: see the deployment notes in ppo_dist).

Usage:  python -m sts2ai.dist_actor --host <learner ip> --port 29500 --trainer v2 --procs 64
"""

import argparse
import importlib
import json
import os
import queue
import secrets
import signal
import socket
import sys
import threading
import time
from multiprocessing.connection import wait

import numpy as np

from sts2ai import dist_proto as D


class _Off:
    """shm.roll[k] stand-in: worker wid writes its rollout to row wid - offset of an (R, T, ...) array."""

    def __init__(self, a, off):
        self.a, self.off = a, off

    def __setitem__(self, idx, v):
        self.a[(idx[0] - self.off,) + tuple(idx[1:])] = v


class _ActorShm:
    def __init__(self, PF, rows, R, off, T, cfg):
        spec = PF.OBS_SPEC
        self.req = {k: PF._shared((rows,) + s, dt) for k, (s, dt) in spec.items()}
        self.res_a = PF._shared((rows,), np.int64)
        self.res_lp = PF._shared((rows,), np.float32)
        self.res_v = PF._shared((rows,), np.float32)
        self.base = {k: PF._shared((R, T) + s, dt) for k, (s, dt) in spec.items()}
        self.roll = {k: _Off(v, off) for k, v in self.base.items()}
        self.stop = PF._shared((1,), np.int64) if cfg.get("flex") else None
        self.eng_timeout = cfg.get("eng_timeout", 0)
        if cfg.get("aux"):
            self.res_aux = PF._shared((rows, 2), np.float32)


class _PackConn:
    """Worker pipe wrapper: a finished rollout is packed in the worker process and sent as bytes."""

    def __init__(self, c, base, j, verify):
        self.c, self.base, self.j, self.verify = c, base, j, verify
        self.kind = None

    def recv(self):
        m = self.c.recv()
        self.kind = m[0]
        return m

    def send(self, msg):
        if self.kind == "rollout" and msg[0] == "ok":
            small, eps = msg[1]
            n = len(small["act"])
            t0 = time.time()
            meta, payload = D.pack_slot(
                {k: v[self.j, :n] for k, v in self.base.items()},
                small,
                eps,
                self.verify,
            )
            meta["t_pack"] = round(time.time() - t0, 4)
            self.c.send(("okp", meta))
            self.c.send_bytes(payload)
        else:
            self.c.send(msg)


def _valid_seeds(x):
    return isinstance(x, list) and all(
        isinstance(s, str) and s.startswith("eval_") for s in x
    )


class Actor:
    def __init__(self, a):
        self.a = a
        self.token = D.get_token(a.token_file)
        self.trainer = D.trainer_name(a.trainer)
        self.code = D.code_hash(self.trainer)
        self.cfg = None
        self.items = 0
        self.cur_tag, self.stop_tag = None, None

    # ------------------------------------------------------------ handshake + setup

    def connect(self):
        s = socket.create_connection((self.a.host, self.a.port), timeout=15)
        D.tune(s)
        typ, h, _, _, _ = D.recv_frame(s, D.HANDSHAKE_HDR, 0, {D.CHAL, D.REFUSE})
        if typ == D.REFUSE:
            raise D.ProtoError("refused: %s" % h.get("why"))
        rn = secrets.token_hex(16)
        D.send_frame(
            s,
            D.AUTH,
            {
                "proto": D.PROTO,
                "mac": D.mac(self.token, h["nonce"], "actor"),
                "nonce": rn,
                "trainer": self.trainer,
                "code": self.code,
                "procs": self.a.procs,
            },
        )
        typ, cfg, _, _, _ = D.recv_frame(s, 1 << 20, 0, {D.CONFIG, D.REFUSE})
        if typ == D.REFUSE:
            print("DIST_ACTOR refused by learner: %s" % cfg.get("why"), flush=True)
            sys.exit(2)
        if not D.mac_ok(self.token, rn, "learner", cfg.pop("mac", None)):
            raise D.ProtoError("learner failed authentication")
        if self.cfg is None:
            self._hs = s
            why = self.setup(cfg)
        else:
            why = (
                None
                if cfg == self.cfg
                else "learner config changed (slots/T/env/net); restart the actor"
            )
        if why:
            D.send_frame(s, D.REFUSE, {"why": why})
            print("DIST_ACTOR refusing: %s" % why, flush=True)
            sys.exit(3)
        D.send_frame(s, D.READY, {"engine": self.engine})
        s.settimeout(None)
        return s

    def setup(self, cfg):
        for k in list(os.environ):
            if k in D.env_to_adopt({k: ""}):
                del os.environ[k]
        os.environ.update(cfg["env"])
        mod = importlib.import_module(
            self.trainer
        )  # ppo.py / env.py / obs2.py read the adopted environment here
        self.v2 = self.trainer == "sts2ai.ppo_fast2"
        if cfg.get("rules"):
            importlib.import_module(
                "sts2ai.obs2"
            ).enable_rules()  # as ppo_fast2.main, before setup_extras
        setup = D.TRAINERS[self.trainer].get("setup")
        if setup and cfg.get("setup_args") is not None:
            getattr(mod, setup)(
                *cfg["setup_args"]
            )  # same pre-fork setup as the learner (v2 extras)
        PF = importlib.import_module("sts2ai.ppo_fast")
        spec = {k: [list(s), np.dtype(dt).str] for k, (s, dt) in PF.OBS_SPEC.items()}
        if spec != cfg["obs_spec"]:
            return "observation spec mismatch"
        if cfg["procs"] != self.a.procs or cfg["trainer"] != self.trainer:
            return "slot count / trainer mismatch"
        import torch

        cli_root = os.environ.get("STS2_CLI_ROOT", "/sts2_ai/sts2-cli")
        self.engine = D.engine_hash(cli_root)
        L, R, T = cfg["offset"], cfg["procs"], cfg["T"]
        self.PF, self.L, self.R, self.T = PF, L, R, T
        self.shm = _ActorShm(PF, L + R, R, L, T, cfg)
        self.shm.req["tg"][:] = D.resolve(D.TRAINERS[self.trainer]["tg_pad"])
        wa = cfg["worker_args"]
        wargs = (wa["act_cap"], wa["reuse"], tuple(wa["asc_levels"]), wa["eval_asc"])
        self.chars = None
        if wa.get(
            "chars"
        ):  # (names, char cdf, levels per char, level cdf per char): shared, refreshed per item
            names, levels = wa["chars"]
            cdf = PF._shared((len(names),), np.float64)
            cdf[:] = np.arange(1, len(names) + 1) / len(names)
            lcdfs = []
            for lv in levels:
                c = PF._shared((len(lv),), np.float64)
                c[:] = np.arange(1, len(lv) + 1) / len(lv)
                lcdfs.append(c)
            self.chars = (names, cdf, [list(lv) for lv in levels], lcdfs)
        if self.v2:
            wfun, wargs = mod.worker_main2, wargs + (self.chars, None)
        else:
            wfun = PF.worker_main
        import multiprocessing as mp

        ctx = mp.get_context("fork")
        self.conns, self.iconns = [], []
        for j in range(R):
            pc, cc = ctx.Pipe()
            ip, ic = ctx.Pipe()
            ctx.Process(
                target=_child,
                args=(
                    wfun,
                    L + j,
                    j,
                    cc,
                    ic,
                    self.shm,
                    bool(cfg["verify"]),
                    [self._hs] + self.conns + self.iconns + [pc, ip],
                    wargs,
                ),
                daemon=True,
            ).start()
            self.conns.append(pc)
            self.iconns.append(ip)
        self.iwid = {c: L + j for j, c in enumerate(self.iconns)}
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
        dev = torch.device("cuda")
        net = D.resolve(D.TRAINERS[self.trainer]["net"])(**cfg["net_cfg"]).to(dev)
        net.train(False)
        sargs, mods = [], {}
        for x in cfg["server_args"]:
            if isinstance(x, dict):
                m = D.resolve(x["cls"])(**x["kw"]).to(dev)
                m.train(False)
                mods[x["module"]] = m
                sargs.append(m)
            else:
                sargs.append(x)
        self.sd = {"net." + k: v for k, v in net.state_dict().items()}
        for name, m in mods.items():
            self.sd.update({name + "." + k: v for k, v in m.state_dict().items()})
        if (
            D.weight_spec({k: v.detach().cpu().numpy() for k, v in self.sd.items()})
            != cfg["wspec"]
        ):
            return "weight names/shapes mismatch"
        self.wspec = cfg["wspec"]
        self.server = getattr(mod, D.TRAINERS[self.trainer]["server"])(
            net, dev, self.shm, *sargs
        )
        self.torch = torch
        self.cfg = cfg
        print(
            "DIST_ACTOR ready: %s, workers w%d..w%d, rows %d, flex %s, modules %s, env=%s"
            % (
                self.trainer,
                L,
                L + R - 1,
                T,
                cfg.get("flex"),
                sorted(mods),
                json.dumps(cfg["env"], sort_keys=True),
            ),
            flush=True,
        )
        return None

    # ------------------------------------------------------------ connection loop

    def run(self):
        delay = 1.0
        while True:
            try:
                s = self.connect()
            except (OSError, D.ProtoError, ConnectionError) as e:
                print(
                    "DIST_ACTOR connect failed (%s); retry in %.0fs" % (e, delay),
                    flush=True,
                )
                time.sleep(delay)
                delay = min(delay * 2, 10.0)
                continue
            delay = 1.0
            print(
                "DIST_ACTOR connected to %s:%d" % (self.a.host, self.a.port), flush=True
            )
            if self.serve(s) == "bye":
                return

    def serve(self, s):
        q, sq = queue.Queue(), queue.Queue()
        threading.Thread(target=self._reader, args=(s, q), daemon=True).start()
        sender = threading.Thread(target=self._sender, args=(s, sq), daemon=True)
        sender.start()
        try:
            while True:
                evs = [q.get()]
                while True:
                    try:
                        evs.append(q.get_nowait())
                    except queue.Empty:
                        break
                work = [e for e in evs if e[0] == "work"]
                term = [e for e in evs if e[0] != "work"]
                if (
                    work
                ):  # only the newest item is current: the learner gave up on older ones
                    try:
                        self.do_work(work[-1], sq, skipped=len(work) - 1)
                    except D.ProtoError as e:  # bad item header: every slot fails (the learner falls back)
                        print("DIST_ACTOR bad work item: %s" % e, flush=True)
                        tag = work[-1][2].get("tag")
                        for j in range(self.R):
                            sq.put((D.SLOTERR, {"tag": tag, "slot": j, "err": str(e)[:300]}))
                        sq.put((D.DONE, {"tag": tag, "stats": {}}))
                if term:
                    e = term[0]
                    print("DIST_ACTOR link: %s" % (e[1:] or (e[0],),), flush=True)
                    if e[0] == "refuse":
                        sys.exit(3)
                    return "bye" if e[0] == "bye" else "lost"
        finally:
            sq.put(None)
            sender.join(30)
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()

    def _reader(self, s, q):
        prev = None
        try:
            while True:
                typ, h, p, dt, nb = D.recv_frame(
                    s, types={D.ROLL, D.EVAL, D.BYE, D.REFUSE, D.STOP}
                )
                if typ == D.STOP:  # --roll_total: batch total reached on the learner
                    self.stop_tag = h.get("tag")
                    if self.shm.stop is not None and self.stop_tag == self.cur_tag:
                        self.shm.stop[0] = 1
                    continue
                if typ == D.BYE:
                    q.put(("bye",))
                    return
                if typ == D.REFUSE:
                    q.put(("refuse", h.get("why")))
                    return
                t0 = time.time()
                raw = D.dec_weights(
                    h["w"], p, prev
                )  # every frame, in order: keeps the xor-delta chain
                prev = raw
                q.put(
                    (
                        "work",
                        typ,
                        h,
                        raw,
                        {
                            "t_wrecv": round(dt, 3),
                            "t_wdec": round(time.time() - t0, 3),
                            "bytes_down": nb,
                        },
                    )
                )
        except Exception as e:
            q.put(("lost", repr(e)[:200]))

    def _sender(self, s, sq):
        dead = False
        while True:
            it = sq.get()
            if it is None:
                return
            if dead:
                continue
            try:
                D.send_frame(s, *it)
            except OSError:
                dead = True

    def _set_cur(self, cur):
        if self.chars is None:
            return
        names, cdf, levels, lcdfs = self.chars
        ok = (
            isinstance(cur, dict)
            and isinstance(cur.get("char_cdf"), list)
            and len(cur["char_cdf"]) == len(names)
            and isinstance(cur.get("lvl_cdf"), list)
            and len(cur["lvl_cdf"]) == len(lcdfs)
            and all(
                isinstance(c, list) and len(c) == len(x)
                for c, x in zip(cur["lvl_cdf"], lcdfs)
            )
        )
        if not ok:
            raise D.ProtoError("bad curriculum header")
        cdf[:] = np.asarray(cur["char_cdf"], np.float64)
        for c, x in zip(cur["lvl_cdf"], lcdfs):
            x[:] = np.asarray(c, np.float64)

    def _eval_msgs(self, seeds):
        if not (isinstance(seeds, list) and len(seeds) == self.R):
            raise D.ProtoError("bad eval seeds")
        out = []
        for x in seeds:
            if _valid_seeds(x):
                out.append(("evaluate", x))
            elif (
                isinstance(x, list)
                and len(x) == 3
                and _valid_seeds(x[0])
                and isinstance(x[1], int)
                and (x[2] is None or (isinstance(x[2], str) and (self.chars is None or x[2] in self.chars[0])))
            ):
                out.append(("evaluate", (x[0], x[1], x[2])))
            else:
                raise D.ProtoError("bad eval seeds")
        return out

    def do_work(self, ev, sq, skipped):
        _, typ, h, raw, st = ev
        torch = self.torch
        t0 = time.time()
        with torch.no_grad():
            for k, arr in D.split_weights(raw, self.wspec).items():
                self.sd[k].copy_(torch.from_numpy(arr))
        torch.cuda.synchronize()
        st["t_load"] = round(time.time() - t0, 3)
        tag = h["tag"]
        flex = typ == D.ROLL and self.shm.stop is not None
        if typ == D.ROLL:
            if h.get("T") != self.T:
                raise RuntimeError("T changed")
            self._set_cur(h.get("cur"))
            msgs = [("rollout", self.T)] * self.R
            if flex:
                self.shm.stop[0] = 1 if self.stop_tag == tag else 0
                self.cur_tag = tag
        else:
            msgs = self._eval_msgs(h.get("seeds"))
        t1 = time.time()
        for c, m in zip(self.conns, msgs):
            c.send(m)
        pending = {c: j for j, c in enumerate(self.conns)}
        nserve, nreq, tpack, nsamp, sent, t_prog = 0, 0, 0.0, 0, 0, 0.0
        while pending:
            ready = wait(self.iconns + list(pending), timeout=0.05 if flex else None)
            reqs = [
                (self.iwid[c], c, c.recv_bytes() == self.PF.REQ_GREEDY)
                for c in ready
                if c in self.iwid
            ]
            if reqs:
                self.server.serve(reqs)
                nserve += 1
                nreq += len(reqs)
                nsamp += sum(1 for r in reqs if not r[2])
            if flex and nsamp != sent and time.time() - t_prog >= 0.05:
                sq.put((D.PROG, {"tag": tag, "n": nsamp}))
                sent, t_prog = nsamp, time.time()
            for c in ready:
                if c not in pending:
                    continue
                j = pending.pop(c)
                m = c.recv()
                if m[0] == "okp":
                    payload = c.recv_bytes()
                    tpack = max(tpack, m[1].get("t_pack", 0.0))
                    sq.put((D.SLOT, {"tag": tag, "slot": j, "meta": m[1]}, [payload]))
                elif m[0] == "ok":
                    sq.put((D.EVALRES, {"tag": tag, "slot": j, "res": m[1]}))
                else:
                    sq.put((D.SLOTERR, {"tag": tag, "slot": j, "err": str(m[1])[:300]}))
        if flex:
            self.cur_tag = None
        st.update(
            {
                "t_roll_remote": round(time.time() - t1, 3),
                "t_pack_max_remote": tpack,
                "remote_mean_batch": round(nreq / max(nserve, 1), 2),
                "remote_sampled": nsamp,
                "skipped": skipped,
            }
        )
        sq.put((D.DONE, {"tag": tag, "stats": st}))
        self.items += 1
        if self.items <= 3 or self.items % 10 == 0:
            print(
                "DIST_ACTOR item %d tag %d %s %s"
                % (
                    self.items,
                    tag,
                    "rollout" if typ == D.ROLL else "eval",
                    json.dumps(st),
                ),
                flush=True,
            )

    def stop(self):
        for c in getattr(self, "conns", []):
            try:
                c.send(("stop",))
            except OSError:
                pass
        time.sleep(1.0)


def _child(wfun, w, j, cc, ic, shm, verify, inherited, wargs):
    # Close the inherited link socket and the parent-side pipe ends: then a dead actor process means EOF
    # here (the worker exits and its engine process sees stdin EOF) instead of an orphan blocked forever.
    for x in inherited:
        x.close()
    try:
        wfun(w, _PackConn(cc, shm.base, j, verify), ic, shm, *wargs)
    except (EOFError, OSError):
        pass


def main():
    ap = argparse.ArgumentParser(prog="dist_actor")
    ap.add_argument("--host", required=True)
    ap.add_argument("--port", type=int, default=29500)
    ap.add_argument("--trainer", default="v2")
    ap.add_argument("--procs", type=int, required=True)
    ap.add_argument("--token_file", default=D.TOKEN_FILE)
    a = ap.parse_args()
    actor = Actor(a)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        actor.run()
    finally:
        actor.stop()
    print("DIST_ACTOR stopped", flush=True)


if __name__ == "__main__":
    main()
