# -*- coding: utf-8 -*-
"""Unit tests of ppo_dist --overlap (weight snapshot for the remote push). Needs CUDA (ppo_fast2.Overlap uses a
CUDA stream). Run: python -m sts2ai.test_dist_overlap [path/to/reference_ppo_dist.py]

The optional reference file (ppo_dist.py without --overlap support) is used for the flag-off equivalence check:
the ROLL frame its _dispatch sends must be byte-identical to the one this ppo_dist sends with the flag off."""

import importlib.util
import socket
import sys
import threading
import time
import types

import numpy as np
import torch

from sts2ai import dist_proto as D
from sts2ai import ppo_dist as PD
from sts2ai import ppo_fast2 as F2


def _mods(dev):
    torch.manual_seed(0)
    net = torch.nn.Sequential(
        torch.nn.Linear(64, 64), torch.nn.LayerNorm(64), torch.nn.Linear(64, 8)
    ).to(dev)
    crit = torch.nn.Linear(64, 1).to(dev)
    return net, crit


def _stub_link(pd, snet, scrit):
    """A Link with just what snapshot() / _dispatch() use (no sockets / relays / threads)."""
    ln = pd.Link.__new__(pd.Link)
    ln.net, ln.mods, ln.R, ln.L, ln.T = snet, {"m1": scrit}, 1, 1, 8
    ln.names = list(ln._state())
    ln.snap, ln.t_snap = None, 0.0
    ln.tag, ln.pend, ln.prev = 0, None, None
    ln.slock = threading.Lock()
    return ln


def _setup_g(pd, overlap):
    pd.G.overlap = overlap
    pd.G.flex = None
    pd.G.a = types.SimpleNamespace(send_timeout=10.0)


def _dispatch_frame(pd, ln):
    """Run ln._dispatch for one rollout item over a socketpair; return (header, payload bytes)."""
    a, b = socket.socketpair()
    try:
        ln.cur = {"sock": a, "cid": 1, "prev": None, "addr": "test"}
        ln._write_row = lambda: None
        cur = {"char_cdf": [1.0], "lvl_cdf": [[1.0]]}
        res = {}
        th = threading.Thread(target=lambda: res.update(f=D.recv_frame(b)))
        th.start()
        ln._dispatch({0: ("rollout", 1, 8, cur)})
        th.join(10)
        typ, h, p, _, _ = res["f"]
        assert typ == D.ROLL
        return h, bytes(p)
    finally:
        a.close()
        b.close()


def _sha_of(mods):
    arrs = []
    for prefix, m in mods:
        arrs += [v.detach().cpu().numpy() for v in m.state_dict().values()]
    return D.enc_weights(arrs, None)[2]["sha"]


def test_snapshot_tracks_sync_only(dev):
    net, crit = _mods(dev)
    import copy

    snet, scrit = copy.deepcopy(net), copy.deepcopy(crit)
    ov = F2.Overlap(F2.serving_pairs([(snet, net), (scrit, crit)]))
    ln = _stub_link(PD, snet, scrit)
    _setup_g(PD, True)
    PD.G.link = ln
    fake = types.SimpleNamespace(Overlap=type("Ov", (F2.Overlap,), {}))
    PD._hook_overlap(fake)
    ov.__class__ = fake.Overlap
    opt = torch.optim.SGD(list(net.parameters()) + list(crit.parameters()), lr=0.1)

    def step():
        opt.zero_grad()
        (
            net(torch.randn(32, 64, device=dev)).square().mean()
            + crit(torch.randn(32, 64, device=dev)).mean()
        ).backward()
        opt.step()

    step()  # trained weights now differ from the serving copy
    ov.sync()
    w1 = _sha_of([("net", net), ("m1", crit)])
    assert _sha_of([("net", snet), ("m1", scrit)]) == w1
    assert D.enc_weights(ln.snap, None)[2]["sha"] == w1, "snapshot != weights at sync"
    h, _ = _dispatch_frame(PD, ln)
    assert h["w"]["sha"] == w1, "pushed weights != weights at sync"
    step()  # "update k" runs: trained weights change, the serving copy and the snapshot must not
    w2 = _sha_of([("net", net), ("m1", crit)])
    assert w2 != w1
    assert D.enc_weights(ln.snap, None)[2]["sha"] == w1
    assert _sha_of([("net", snet), ("m1", scrit)]) == w1
    ov.sync()  # next rollout: weights after that update
    assert D.enc_weights(ln.snap, None)[2]["sha"] == w2
    h, _ = _dispatch_frame(PD, ln)
    assert h["w"]["sha"] == w2
    print(
        "ok snapshot_tracks_sync_only (sha %s -> %s, t_snap %.4fs)"
        % (w1[:10], w2[:10], ln.t_snap)
    )


def test_flag_off_reads_live_state(dev, ref_path):
    import copy

    net, crit = _mods(dev)
    snet, scrit = copy.deepcopy(net), copy.deepcopy(crit)
    ln = _stub_link(PD, snet, scrit)
    _setup_g(PD, False)
    ln.snap = [
        np.zeros_like(x)
        for x in [v.detach().cpu().numpy() for v in ln._state().values()]
    ]  # must be ignored
    h, p = _dispatch_frame(PD, ln)
    assert h["w"]["sha"] == _sha_of([("net", snet), ("m1", scrit)])
    print("ok flag_off_reads_live_state")
    if ref_path:
        spec = importlib.util.spec_from_file_location("ppo_dist_ref", ref_path)
        ref = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ref)
        assert not hasattr(ref, "_hook_overlap"), (
            "reference must be the ppo_dist without --overlap"
        )
        ref.G.flex, ref.G.a = None, types.SimpleNamespace(send_timeout=10.0)
        lr = _stub_link(ref, snet, scrit)
        h2, p2 = _dispatch_frame(ref, lr)
        h.pop("tag"), h2.pop("tag")
        assert h == h2 and p == p2, (
            "flag-off ROLL frame differs from the reference ppo_dist"
        )
        print(
            "ok flag_off_frame_identical_to_reference (%d payload bytes, sha %s)"
            % (len(p), h["w"]["sha"][:10])
        )


def test_push_not_queued_behind_update(dev):
    """Why the snapshot: a device->host copy from another thread waits for kernels already queued on the default
    stream (the update). Measures both while ~1-2 s of matmuls are queued."""
    import copy

    net, crit = _mods(dev)
    snet = copy.deepcopy(net)
    x = torch.randn(4096, 4096, device=dev)
    torch.cuda.synchronize()
    t0 = time.time()
    for _ in range(20):
        x = x @ x
        x = x / x.norm()
    torch.cuda.synchronize()
    per = (time.time() - t0) / 20
    n = int(1.5 / max(per, 1e-4))
    snap = [v.detach().cpu().numpy() for v in snet.state_dict().values()]
    for _ in range(n):  # "update" kernels queued on the default stream, not waited for
        x = x @ x
        x = x / x.norm()
    out = {}

    def ctl():
        t = time.time()
        D.enc_weights(snap, None)
        out["snap"] = time.time() - t
        t = time.time()
        [v.detach().cpu().numpy() for v in snet.state_dict().values()]
        out["live"] = time.time() - t

    th = threading.Thread(target=ctl)
    th.start()
    th.join()
    torch.cuda.synchronize()
    print(
        "ok push_latency: snapshot encode %.4fs, live D2H from controller thread %.3fs (with ~%.1fs of kernels queued)"
        % (out["snap"], out["live"], n * per)
    )
    assert out["live"] > 10 * out["snap"] or out["live"] > 0.3


def main():
    dev = torch.device("cuda")
    ref = sys.argv[1] if len(sys.argv) > 1 else ""
    test_snapshot_tracks_sync_only(dev)
    test_flag_off_reads_live_state(dev, ref)
    test_push_not_queued_behind_update(dev)
    print("ALL OK")


if __name__ == "__main__":
    main()
