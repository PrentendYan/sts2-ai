# -*- coding: utf-8 -*-
"""PPO v1 with batched GPU inference. Same algorithm as ppo.py; throughput change only.

Workers run ppo.Actor unchanged (game, legal actions, encode, reward, guards, GAE) except that
Actor._policy writes the encoded observation into a shared-memory row and asks the learner
process, which serves all workers' requests in one batched forward of the learner net on the GPU.
Rollout observations come back through shared memory instead of the pipe.
Checkpoints, log rows and eval files are the same as ppo.py's.
"""

import argparse
import json
import multiprocessing as mp
import os
import time
from multiprocessing.connection import wait

import numpy as np
import torch

from sts2ai.model import Net, load_compat
from sts2ai.model import same_shapes
from sts2ai.obs import A_MAX, F_TOK, L_MAX, N_GLOB, OBS_KEYS
from sts2ai.ppo import Actor, RestartLog, split_restart, summarize

OBS_SPEC = {
    "tg": ((L_MAX,), np.int64),
    "ti": ((L_MAX,), np.int64),
    "tf": ((L_MAX, F_TOK), np.float32),
    "gl": ((N_GLOB,), np.float32),
    "at": ((A_MAX,), np.int64),
    "asub": ((A_MAX,), np.int64),
    "atar": ((A_MAX,), np.int64),
    "am": ((A_MAX,), np.bool_),
}
REQ_SAMPLE, REQ_GREEDY = b"s", b"g"
DEBUG = os.environ.get("STS2_FAST_DEBUG") == "1"


def _shared(shape, dtype):
    """Anonymous shared numpy array (inherited by forked workers)."""
    tdt = torch.from_numpy(np.zeros(0, dtype)).dtype
    return torch.zeros(shape, dtype=tdt).share_memory_().numpy()


class Shm:
    """req[k][w]: worker w's pending observation; res_*: its answer; roll[k][w, :T]: its rollout obs."""

    def __init__(self, procs, T):
        self.req = {k: _shared((procs,) + s, dt) for k, (s, dt) in OBS_SPEC.items()}
        self.res_a = _shared((procs,), np.int64)
        self.res_lp = _shared((procs,), np.float32)
        self.res_v = _shared((procs,), np.float32)
        self.roll = {k: _shared((procs, T) + s, dt) for k, (s, dt) in OBS_SPEC.items()}


class RemoteActor(Actor):
    """ppo.Actor whose policy runs in the learner process."""

    def __init__(self, wid, act_cap, reuse, asc_levels, eval_asc, shm, iconn):
        super().__init__(wid, act_cap, reuse, asc_levels, eval_asc)
        self.net = None
        self.shm, self.iconn = shm, iconn

    def _policy(self, obs, greedy):
        w, sh = self.wid, self.shm
        for k in OBS_KEYS:
            sh.req[k][w] = obs[k]
        self.iconn.send_bytes(REQ_GREEDY if greedy else REQ_SAMPLE)
        self.iconn.recv_bytes()
        if greedy:
            return int(sh.res_a[w]), 0.0, float(sh.res_v[w])
        return int(sh.res_a[w]), float(sh.res_lp[w]), float(sh.res_v[w])


def worker_main(wid, conn, iconn, shm, act_cap, reuse, asc_levels=(0,), eval_asc=0):
    torch.set_num_threads(1)
    os.nice(19)
    actor = RemoteActor(wid, act_cap, reuse, asc_levels, eval_asc, shm, iconn)
    while True:
        msg = conn.recv()
        if msg[0] == "stop":
            actor.env.close()
            return
        try:
            if msg[0] == "rollout":
                out, eps = actor.rollout(msg[1])
                n = len(out["act"])
                for k in OBS_KEYS:
                    shm.roll[k][wid, :n] = out[k]
                small = {k: out[k] for k in ("act", "logp", "adv", "ret")}
                conn.send(("ok", (small, eps)))
            else:
                conn.send(("ok", actor.evaluate(msg[1])))
        except Exception as e:
            actor.env.close()
            actor.state = None
            conn.send(("err", repr(e)[:300]))


class Server:
    """Batched inference for all workers. Always forwards all rows so a row's output does not depend on
    which other workers happen to be waiting (fixed shapes -> deterministic per-row results)."""

    def __init__(self, net, dev, shm):
        self.net, self.dev, self.shm = net, dev, shm
        self.host = [torch.from_numpy(shm.req[k]) for k in OBS_KEYS]
        self.cuda = dev.type == "cuda"
        if self.cuda:
            for (
                t
            ) in self.host:  # pin the shared request rows in place for fast async H2D
                try:
                    r = torch.cuda.cudart().cudaHostRegister(
                        t.data_ptr(), t.numel() * t.element_size(), 0
                    )
                    if int(r) != 0:
                        raise RuntimeError(r)
                except Exception as e:
                    print(
                        "WARN cudaHostRegister failed (%r); using pageable copies"
                        % (e,),
                        flush=True,
                    )
                    break
        self.x = [t.to(dev) for t in self.host]
        self.graph = None
        if self.cuda:
            s = torch.cuda.Stream()
            s.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(s), torch.no_grad():
                for _ in range(3):
                    self._compute()
            torch.cuda.current_stream().wait_stream(s)
            self.graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(self.graph), torch.no_grad():
                self.out = self._compute()

    def _compute(self):
        """Rows: sampled action, its log-prob, greedy (argmax) action, value. Sampling is Gumbel-max on the
        same logits, i.e. an exact draw from Categorical(logits=logits) as in ppo.Actor._policy."""
        logits, v = self.net(*self.x)
        lsm = torch.log_softmax(logits, dim=1)
        u = torch.rand_like(logits)
        a_s = torch.argmax(logits - torch.log(-torch.log(u)), dim=1)
        lp = lsm.gather(1, a_s.unsqueeze(1)).squeeze(1)
        a_g = torch.argmax(logits, dim=1)
        return torch.stack([a_s.float(), lp, a_g.float(), v])

    @torch.no_grad()
    def serve(self, reqs):
        """reqs: list of (wid, conn, greedy). Forwards all rows (fixed shape)."""
        for dst, src in zip(self.x, self.host):
            dst.copy_(src, non_blocking=True)
        if self.graph is not None:
            self.graph.replay()
            out = self.out.cpu().numpy()
        else:
            out = self._compute().cpu().numpy()
        sh = self.shm
        for w, c, greedy in reqs:
            if greedy:
                sh.res_a[w] = int(out[2, w])
                sh.res_lp[w] = 0.0
            else:
                sh.res_a[w] = int(out[0, w])
                sh.res_lp[w] = out[1, w]
            sh.res_v[w] = out[3, w]
            c.send_bytes(b".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=24)
    ap.add_argument("--T", type=int, default=512)
    ap.add_argument("--iters", type=int, default=100000)
    ap.add_argument("--act_cap", type=int, default=1)
    ap.add_argument("--ascensions", default="0")
    ap.add_argument("--eval_asc", type=int, default=0)
    ap.add_argument("--reuse", type=int, default=200)
    ap.add_argument("--eval_every", type=int, default=50)
    ap.add_argument("--ckpt_every", type=int, default=25)
    ap.add_argument("--eval_n", type=int, default=1000)
    ap.add_argument("--out", default="runs/ppo_v1")
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--ent", type=float, default=0.01)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--mb", type=int, default=2048)
    ap.add_argument("--resume", default="")
    ap.add_argument(
        "--eval_only",
        type=int,
        default=0,
        help="1: one eval point of --resume, then exit",
    )
    ap.add_argument("--eval_out", default="", help="eval_only: per-seed jsonl path")
    a = ap.parse_args()
    asc_levels = tuple(int(x) for x in a.ascensions.split(","))
    os.makedirs(a.out, exist_ok=True)
    shm = Shm(a.procs, a.T)
    ctx = mp.get_context("fork")
    conns, iconns = [], []
    for w in range(a.procs):
        pc, cc = ctx.Pipe()
        ip, ic = ctx.Pipe()
        ctx.Process(
            target=worker_main,
            args=(w, cc, ic, shm, a.act_cap, a.reuse, asc_levels, a.eval_asc),
            daemon=True,
        ).start()
        conns.append(pc)
        iconns.append(ip)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = Net().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=a.lr, eps=1e-5)
    it0, total = 0, 0
    if a.resume:
        ck = torch.load(a.resume, map_location=dev)
        load_compat(net, ck["net"])
        if "opt" in ck and same_shapes(net, ck["net"]):
            opt.load_state_dict(ck["opt"])
        it0, total = ck["iter"], ck["steps"]
    net.train(False)
    server = Server(net, dev, shm)
    eval_seeds = ["eval_%05d" % i for i in range(a.eval_n)]
    log = open(os.path.join(a.out, "log.jsonl"), "a")
    recent = []
    rslog = RestartLog()
    iwid = {c: w for w, c in enumerate(iconns)}

    def gather(kind, payloads):
        for c, pl in zip(conns, payloads):
            c.send((kind, pl))
        outs = [None] * a.procs
        pending = {c: w for w, c in enumerate(conns)}
        t0, fin, nserve, nreq, tserve = time.time(), [], 0, 0, 0.0
        while pending:
            ready = wait(iconns + list(pending))
            reqs = [
                (iwid[c], c, c.recv_bytes() == REQ_GREEDY) for c in ready if c in iwid
            ]
            if reqs:
                t1 = time.time()
                server.serve(reqs)
                tserve += time.time() - t1
                nserve += 1
                nreq += len(reqs)
            for c in ready:
                if c in pending:
                    outs[pending.pop(c)] = c.recv()
                    fin.append(time.time() - t0)
        if DEBUG:
            print(
                "GATHER %s first=%.1f median=%.1f last=%.1f serves=%d mean_batch=%.1f serve_s=%.2f"
                % (
                    kind,
                    fin[0],
                    fin[len(fin) // 2],
                    fin[-1],
                    nserve,
                    nreq / max(nserve, 1),
                    tserve,
                ),
                flush=True,
            )
        res, errs = [], 0
        for w, (st, val) in enumerate(outs):
            if st == "ok":
                res.append((w, val))
            else:
                errs += 1
                print("WORKER_ERR", val, flush=True)
        return res, errs

    def run_eval_point(it, path):
        t0 = time.time()
        outs, errs = gather(
            "evaluate", [eval_seeds[w :: a.procs] for w in range(a.procs)]
        )
        res = [r for _, o in outs for r in o]
        s = summarize(res)
        s.update(
            {
                "kind": "eval",
                "iter": it,
                "steps": total,
                "secs": round(time.time() - t0, 1),
                "worker_errs": errs,
            }
        )
        with open(path, "w") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")
        log.write(json.dumps(s) + "\n")
        log.flush()
        print("EVAL", json.dumps(s), flush=True)

    if a.eval_only:
        run_eval_point(
            it0, a.eval_out or os.path.join(a.out, "eval_it%05d.jsonl" % it0)
        )
        for c in conns:
            c.send(("stop",))
        return

    for it in range(it0 + 1, a.iters + 1):
        t0 = time.time()
        outs, errs = gather("rollout", [a.T] * a.procs)
        t_roll = time.time() - t0
        eps, rs_stats = split_restart([e for _, o in outs for e in o[1]])
        recent = (recent + [e for e in eps if not e.get("restart")])[-2000:]
        if rs_stats:
            rslog.add(eps, rs_stats)
        data = {}
        for k in OBS_KEYS:
            rows = [
                torch.from_numpy(shm.roll[k][w, : len(o[0]["act"])]) for w, o in outs
            ]
            data[k] = torch.cat(rows).to(dev)
        for k in ["act", "logp", "adv", "ret"]:
            data[k] = torch.from_numpy(np.concatenate([o[0][k] for _, o in outs])).to(
                dev
            )
        n = data["act"].shape[0]
        total += n
        adv = data["adv"]
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        stats = {"pl": 0.0, "vl": 0.0, "ent": 0.0, "kl": 0.0, "nb": 0}
        net.train(True)
        for _ in range(a.epochs):
            perm = torch.randperm(n, device=dev)
            for i in range(0, n, a.mb):
                ix = perm[i : i + a.mb]
                logits, v = net(*[data[k][ix] for k in OBS_KEYS])
                dist = torch.distributions.Categorical(logits=logits)
                lp = dist.log_prob(data["act"][ix])
                ratio = torch.exp(lp - data["logp"][ix])
                ad = adv[ix]
                pl = -torch.min(ratio * ad, torch.clamp(ratio, 0.8, 1.2) * ad).mean()
                vl = 0.5 * (v - data["ret"][ix]).pow(2).mean()
                ent = dist.entropy().mean()
                loss = pl + 0.5 * vl - a.ent * ent
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 0.5)
                opt.step()
                stats["pl"] += pl.item()
                stats["vl"] += vl.item()
                stats["ent"] += ent.item()
                stats["kl"] += float((data["logp"][ix] - lp).mean())
                stats["nb"] += 1
        net.train(False)
        nb = max(stats.pop("nb"), 1)
        row = {
            "kind": "train",
            "iter": it,
            "steps": total,
            "sps": round(n / (time.time() - t0), 1),
            "t_roll": round(t_roll, 1),
            "worker_errs": errs,
            "train_recent": summarize(recent),
        }
        if rs_stats:
            row["restart"] = rslog.summary(recent)
        row.update({k: round(v / nb, 4) for k, v in stats.items()})
        log.write(json.dumps(row) + "\n")
        log.flush()
        if it % 5 == 0 or it <= 3:
            print("TRAIN", json.dumps(row), flush=True)
        if it % a.ckpt_every == 0 and it % a.eval_every != 0:
            # rolling checkpoint so a restart never loses more than ckpt_every iterations
            tmp = os.path.join(a.out, "ckpt_latest.tmp")
            torch.save({"net": net.state_dict(), "opt": opt.state_dict(), "iter": it, "steps": total}, tmp)
            os.replace(tmp, os.path.join(a.out, "ckpt_latest.pt"))
        if it % a.eval_every == 0:
            torch.save(
                {
                    "net": net.state_dict(),
                    "opt": opt.state_dict(),
                    "iter": it,
                    "steps": total,
                },
                os.path.join(a.out, "ckpt_it%05d.pt" % it),
            )
            run_eval_point(it, os.path.join(a.out, "eval_it%05d.jsonl" % it))
    for c in conns:
        c.send(("stop",))


if __name__ == "__main__":
    main()
