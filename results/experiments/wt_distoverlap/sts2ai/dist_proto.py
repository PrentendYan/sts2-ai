# -*- coding: utf-8 -*-
"""Wire protocol + lossless rollout/weight packing for the two-machine PPO trainer (ppo_dist / dist_actor).

Stdlib + numpy only, and no sts2ai engine/trainer imports at module level, so the actor side can adopt the
learner's environment variables before ppo.py / env.py read them at import.

Frame: 17-byte prefix  magic "S2DP" | type u8 | header_len u32 | payload_len u64  (big endian), then a UTF-8
JSON object header, then raw payload bytes. Received data is only ever decoded as JSON or as numpy buffers
described by the JSON header, validated against the expected observation spec before use.

Auth: both ends prove knowledge of a shared token (HMAC-SHA256 over fresh nonces). The token is read from a
root-only file (default /.sts2_dist_token, mode 0600, owner root; override path with --token_file), never
from the command line or the environment.
"""

import hashlib
import hmac
import json
import os
import select
import socket
import struct
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

MAGIC = b"S2DP"
PROTO = 2
PREFIX = struct.Struct(">4sBIQ")
(CHAL, AUTH, CONFIG, READY, REFUSE, ROLL, EVAL, SLOT, SLOTERR, EVALRES, DONE, BYE, PROG, STOP) = (
    range(1, 15)
)
TYPES = frozenset(range(1, 15))
TOKEN_FILE = "/.sts2_dist_token"
MAX_HDR = 4 << 20
MAX_PAYLOAD = 1 << 31
HANDSHAKE_HDR = 1 << 16
ZLEVEL = 1
_NCHUNK = 8  # weight payload compressed in parallel chunks (zlib releases the GIL)
_POOL = ThreadPoolExecutor(_NCHUNK)

# trainer module -> (inference server class name, model module:class, files whose bytes must match on both ends)
_COMMON = [
    "__init__.py",
    "actions.py",
    "env.py",
    "obs.py",
    "model.py",
    "ppo.py",
    "ppo_fast.py",
    "dist_proto.py",
    "ppo_dist.py",
    "dist_actor.py",
]
TRAINERS = {
    "sts2ai.ppo_fast": {
        "server": "Server",
        "net": "sts2ai.model:Net",
        "tg_pad": "sts2ai.obs:G",
        "files": _COMMON,
    },
    "sts2ai.ppo_fast2": {
        "server": "Server2",
        "net": "sts2ai.model2:Net2",
        "tg_pad": "sts2ai.obs2:G2",
        "setup": "setup_extras",
        "files": _COMMON + ["obs2.py", "obs_rules.py", "model2.py", "priv2.py", "ppo_fast2.py"],
    },
}
ALIASES = {"v1": "sts2ai.ppo_fast", "v2": "sts2ai.ppo_fast2"}


def resolve(ref):
    """"pkg.module:attr" -> object (imported lazily)."""
    import importlib

    mod, attr = ref.split(":")
    return getattr(importlib.import_module(mod), attr)


def net_cfg(trainer, net):
    """Constructor kwargs that rebuild the learner's net on the actor side."""
    if trainer == "sts2ai.ppo_fast2":
        b = net.blocks[0]
        cfg = {"d": net.d, "layers": len(net.blocks), "heads": b.h, "ff": b.ff[0].out_features}
        if getattr(net, "rules", 0):
            cfg["rules"] = 1
        return cfg
    return {}


# extra inference-server modules (positional Server2 args) rebuilt on the actor side: class -> constructor kwargs
MODULES = {
    "Critic": ("sts2ai.priv2:Critic", lambda m: {}),
    "AuxHeads": ("sts2ai.ppo_fast2:AuxHeads", lambda m: {"hdim": m.f[0].in_features}),
}


def module_ref(m):
    k = type(m).__name__
    if k not in MODULES:
        raise SystemExit("ppo_dist: inference server module %s is not supported" % k)
    ref, kw = MODULES[k]
    return {"cls": ref, "kw": kw(m)}


def trainer_name(s):
    s = ALIASES.get(s, s)
    if s not in TRAINERS:
        raise SystemExit(
            "unknown trainer %r (known: %s)"
            % (s, ", ".join(list(ALIASES) + list(TRAINERS)))
        )
    return s


def env_to_adopt(environ):
    """Environment the actor side copies from the learner: everything the trainer/engine reads (STS2_*,
    DOTNET_GC*), never the dist token/settings."""
    return {
        k: v
        for k, v in environ.items()
        if (k.startswith("STS2_") and not k.startswith("STS2_DIST"))
        or k.startswith("DOTNET_GC")
    }


def code_hash(trainer):
    pkg = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha256()
    for f in TRAINERS[trainer]["files"]:
        h.update(f.encode() + b"\0")
        with open(os.path.join(pkg, f), "rb") as fh:
            h.update(hashlib.sha256(fh.read()).digest())
    return h.hexdigest()


def engine_hash(cli_root):
    d = os.path.join(cli_root, "src", "Sts2Headless", "bin", "Release", "net9.0")
    h = hashlib.sha256()
    names = sorted(f for f in os.listdir(d) if f.endswith(".dll"))
    if not names:
        raise RuntimeError("no engine dlls in %s" % d)
    for f in names:
        h.update(f.encode() + b"\0")
        with open(os.path.join(d, f), "rb") as fh:
            h.update(hashlib.sha256(fh.read()).digest())
    return h.hexdigest()


def mac(token, nonce_hex, role):
    return hmac.new(
        token.encode(), bytes.fromhex(nonce_hex) + role.encode(), hashlib.sha256
    ).hexdigest()


def mac_ok(token, nonce_hex, role, got):
    return isinstance(got, str) and hmac.compare_digest(
        mac(token, nonce_hex, role), got
    )


def get_token(path=None):
    """Shared secret from a root-only file (same content on both machines)."""
    path = path or TOKEN_FILE
    try:
        st = os.stat(path)
    except OSError:
        raise SystemExit("token file %s missing (create it with mode 0600 on both machines)" % path)
    if st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise SystemExit("token file %s must be owned by this user with mode 0600" % path)
    with open(path) as f:
        tok = f.read().strip()
    if len(tok) < 32:
        raise SystemExit("token in %s is too short (>= 32 chars)" % path)
    return tok


# ---------------------------------------------------------------- framing


class ProtoError(Exception):
    pass


def _recv_exact(sock, n):
    buf = bytearray(n)
    view, got = memoryview(buf), 0
    while got < n:
        k = sock.recv_into(view[got:], min(n - got, 1 << 22))
        if k == 0:
            raise ConnectionError("peer closed")
        got += k
    return buf


def _jdefault(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    raise TypeError(type(o).__name__)


def _send_dl(sock, buf, deadline):
    """sendall that gives up at `deadline` (time.time()): a peer that stopped reading (frozen process, full
    buffers) raises TimeoutError instead of blocking the caller forever. Non-blocking sends + poll."""
    mv = memoryview(buf).cast("B")
    po = select.poll()  # poll, not select(): the learner holds more than 1024 descriptors at 128 workers
    po.register(sock, select.POLLOUT)
    while mv:
        left = deadline - time.time()
        if left <= 0:
            raise TimeoutError("send deadline exceeded")
        if not po.poll(min(left, 1.0) * 1000):
            continue
        try:
            k = sock.send(mv[: 1 << 20], socket.MSG_DONTWAIT)
        except BlockingIOError:
            continue
        mv = mv[k:]


def send_frame(sock, typ, hdr, parts=(), deadline=None):
    h = json.dumps(hdr, separators=(",", ":"), default=_jdefault).encode()
    plen = sum(len(p) for p in parts)
    head = PREFIX.pack(MAGIC, typ, len(h), plen) + h
    if deadline is None:
        sock.sendall(head)
        for p in parts:
            sock.sendall(p)
    else:
        _send_dl(sock, head, deadline)
        for p in parts:
            _send_dl(sock, p, deadline)
    return PREFIX.size + len(h) + plen


def recv_frame(sock, max_hdr=MAX_HDR, max_payload=MAX_PAYLOAD, types=TYPES):
    """-> (type, header dict, payload bytearray, seconds from end of prefix to end of payload, total bytes)."""
    magic, typ, hlen, plen = PREFIX.unpack(bytes(_recv_exact(sock, PREFIX.size)))
    if magic != MAGIC or typ not in types or hlen > max_hdr or plen > max_payload:
        raise ProtoError("bad frame prefix")
    t0 = time.time()
    hdr = json.loads(bytes(_recv_exact(sock, hlen)).decode("utf-8")) if hlen else {}
    if not isinstance(hdr, dict):
        raise ProtoError("header is not an object")
    payload = _recv_exact(sock, plen) if plen else bytearray()
    return typ, hdr, payload, time.time() - t0, PREFIX.size + hlen + plen


def tune(sock):
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)  # a vanished peer machine ends the link
    for opt, v in (("TCP_KEEPIDLE", 30), ("TCP_KEEPINTVL", 10), ("TCP_KEEPCNT", 3)):
        if hasattr(socket, opt):
            sock.setsockopt(socket.IPPROTO_TCP, getattr(socket, opt), v)
    for opt in (socket.SO_SNDBUF, socket.SO_RCVBUF):
        try:
            sock.setsockopt(socket.SOL_SOCKET, opt, 8 << 20)
        except OSError:
            pass


# ---------------------------------------------------------------- lossless buffers

_UNS = {1: np.uint8, 2: np.uint16, 4: np.uint32, 8: np.uint64}


def _uview(x):
    """Same bytes viewed as unsigned ints (exact bit comparisons: -0.0 != 0.0, NaN payloads kept)."""
    return x.view(_UNS[x.dtype.itemsize])


def _enc(u):
    """u: unsigned-int array. Narrow to the smallest unsigned type holding its max, byte-shuffle, zlib."""
    u = np.ascontiguousarray(u).reshape(-1)
    nd = u.dtype
    if u.size:
        m = int(u.max())
        for t in (np.uint8, np.uint16, np.uint32):
            if np.dtype(t).itemsize < nd.itemsize and m <= np.iinfo(t).max:
                nd = np.dtype(t)
                break
    v = u.astype(nd, copy=False)
    b = (
        v.view(np.uint8).reshape(-1, nd.itemsize).T.tobytes()
        if nd.itemsize > 1
        else v.tobytes()
    )
    return {"ndt": nd.str, "raw": len(b)}, zlib.compress(b, ZLEVEL)


def _dec(desc, blob, udt, count):
    nd = np.dtype(desc["ndt"])
    if (
        nd.kind != "u"
        or nd.itemsize > np.dtype(udt).itemsize
        or desc["raw"] != count * nd.itemsize
    ):
        raise ProtoError("bad buffer descriptor")
    d = zlib.decompressobj()
    b = d.decompress(bytes(blob), desc["raw"])
    if len(b) != desc["raw"] or d.unconsumed_tail or not d.eof:
        raise ProtoError("bad compressed buffer")
    a = np.frombuffer(b, np.uint8)
    if nd.itemsize > 1:
        a = a.reshape(nd.itemsize, count).T.copy()
    return a.view(nd).reshape(-1).astype(udt)


def pack_slot(obs, small, eps, verify=False):
    """One worker's rollout -> (meta, payload). obs[k]: (n, A, ...) array; small: act/logp/adv/ret (n,).

    Obs arrays are trimmed per transition along axis 1: the trailing run of entries equal (bitwise) to a pad
    value is dropped and only its start is kept (pad = the last entry of the first transition; the scheme is
    exact for any pad, it is just smallest when the pad is the encoder's padding). Then integer narrowing,
    byte shuffle, zlib. Every field round-trips bit-identically.
    """
    meta, parts, off = {"keys": {}, "small": {}}, [], 0
    n = len(small["act"])
    meta["n"] = n
    for k, x in obs.items():
        u = _uview(np.ascontiguousarray(x))
        if u.ndim == 1:  # one scalar per transition (e.g. obs2 "ch"): a length-1 entry axis
            u = u.reshape(-1, 1)
        A = u.shape[1]
        pad = u[0, -1].copy() if n else np.zeros(u.shape[2:], u.dtype)
        neq = u != pad
        if neq.ndim > 2:
            neq = neq.reshape(n, A, int(np.prod(u.shape[2:]))).any(2)
        last = (
            np.where(neq.any(1), A - np.argmax(neq[:, ::-1], axis=1), 0)
            if n
            else np.zeros(0, np.int64)
        )
        mask = np.arange(A)[None, :] < last[:, None]
        dl, bl = _enc(last.astype(np.uint64))
        dd, bd = _enc(u[mask])
        e = {
            "dt": x.dtype.str,
            "shape": list(x.shape[1:]),
            "pad": pad.tobytes().hex(),
            "len": dl,
            "data": dd,
            "count": int(last.sum()),
            "at": [off, len(bl), len(bd)],
        }
        if verify:
            e["sha"] = hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
        parts += [bl, bd]
        off += len(bl) + len(bd)
        meta["keys"][k] = e
    for k, x in small.items():
        x = np.ascontiguousarray(x)
        d, b = _enc(_uview(x))
        e = {"dt": x.dtype.str, "data": d, "at": [off, len(b)]}
        if verify:
            e["sha"] = hashlib.sha256(x.tobytes()).hexdigest()
        parts.append(b)
        off += len(b)
        meta["small"][k] = e
    meta["eps"] = json.loads(json.dumps(eps, default=_jdefault))
    meta["raw_bytes"] = int(
        sum(np.asarray(x).nbytes for x in obs.values())
        + sum(np.asarray(x).nbytes for x in small.values())
    )
    return meta, b"".join(parts)


SMALL_DT = {"act": np.int64, "logp": np.float32, "adv": np.float32, "ret": np.float32}
AUX_DT = {"t_win": np.float32, "t_flr": np.float32, "t_hp": np.float32}  # ppo_fast2 --aux_coef targets


def unpack_slot(meta, payload, spec, T, out_rows, small_dt=SMALL_DT):
    """Validate + decode into out_rows[k] (writable (T, ...) arrays, e.g. shm.roll[k][w]).
    spec: {key: (per-transition shape, dtype)}; small_dt: the per-transition fields expected besides the obs.
    Returns (n, small dict, eps, verify result or None)."""
    n = meta.get("n")
    if (
        not isinstance(n, int)
        or not 0 <= n <= T
        or set(meta.get("keys", {})) != set(spec)
    ):
        raise ProtoError("slot meta does not match the observation spec")
    if set(meta.get("small", {})) != set(small_dt):
        raise ProtoError("slot meta has unexpected rollout fields")
    mv = memoryview(payload)
    vok = None
    for k, (shape, dt) in spec.items():
        e = meta["keys"][k]
        dt = np.dtype(dt)
        if np.dtype(e["dt"]) != dt or tuple(e["shape"]) != tuple(shape):
            raise ProtoError("dtype/shape mismatch for %s" % k)
        o, ll, ld = e["at"]
        if o < 0 or o + ll + ld > len(mv):
            raise ProtoError("buffer out of range")
        shape = tuple(shape) or (1,)  # scalar per transition: packed with a length-1 entry axis
        A = shape[0]
        rest = int(np.prod(shape[1:])) if len(shape) > 1 else 1
        last = _dec(e["len"], mv[o : o + ll], np.int64, n)
        if (n and (last.min() < 0 or last.max() > A)) or int(last.sum()) != e["count"]:
            raise ProtoError("bad lengths for %s" % k)
        udt = _UNS[dt.itemsize]
        data = _dec(e["data"], mv[o + ll : o + ll + ld], udt, e["count"] * rest)
        pad = np.frombuffer(bytes.fromhex(e["pad"]), udt)
        if pad.size != rest:
            raise ProtoError("bad pad for %s" % k)
        dst = _uview(out_rows[k][:n]).reshape((n,) + shape)
        dst[...] = pad.reshape(tuple(shape[1:])) if len(shape) > 1 else pad[0]
        mask = np.arange(A)[None, :] < last[:, None]
        dst[mask] = data.reshape((e["count"],) + tuple(shape[1:]))
        if "sha" in e:
            ok = (
                hashlib.sha256(
                    np.ascontiguousarray(out_rows[k][:n]).tobytes()
                ).hexdigest()
                == e["sha"]
            )
            vok = ok if vok is None else (vok and ok)
    small = {}
    for k, dt in small_dt.items():
        e = meta["small"][k]
        dt = np.dtype(dt)
        if np.dtype(e["dt"]) != dt:
            raise ProtoError("dtype mismatch for %s" % k)
        o, lb = e["at"]
        if o < 0 or o + lb > len(mv):
            raise ProtoError("buffer out of range")
        small[k] = _dec(e["data"], mv[o : o + lb], _UNS[dt.itemsize], n).view(dt)
        if "sha" in e:
            ok = hashlib.sha256(small[k].tobytes()).hexdigest() == e["sha"]
            vok = ok if vok is None else (vok and ok)
    eps = meta.get("eps")
    if not isinstance(eps, list) or not all(isinstance(x, dict) for x in eps):
        raise ProtoError("bad eps")
    return n, small, eps, vok


# ---------------------------------------------------------------- weights (exact fp32, xor-delta + shuffle + zlib)


def weight_spec(sd_np):
    return [[k, list(v.shape), v.dtype.str] for k, v in sd_np.items()]


def enc_weights(arrs, prev):
    """arrs: numpy arrays in state_dict order; prev: raw uint8 array of the previous version sent on this
    connection, or None. -> (raw uint8 array, payload, desc). Exact: the receiver rebuilds raw bit for bit."""
    raw = np.concatenate(
        [np.ascontiguousarray(a).reshape(-1).view(np.uint8) for a in arrs]
    )
    w = 4 if all(a.dtype.itemsize == 4 for a in arrs) else 1
    x = raw if prev is None else (raw.view(_UNS[w]) ^ prev.view(_UNS[w])).view(np.uint8)
    b = x.reshape(-1, w).T.tobytes() if w > 1 else x.tobytes()
    step = -(-len(b) // _NCHUNK)
    blobs = list(_POOL.map(lambda i: zlib.compress(b[i:i + step], ZLEVEL), range(0, len(b), step)))
    desc = {
        "raw": int(raw.size),
        "w": w,
        "delta": prev is not None,
        "sha": hashlib.sha256(raw).hexdigest(),
        "chunks": [len(x) for x in blobs],
    }
    return raw, b"".join(blobs), desc


def dec_weights(desc, payload, prev):
    n, w = desc["raw"], desc["w"]
    if w not in (1, 4) or n % w or n > MAX_PAYLOAD:
        raise ProtoError("bad weight descriptor")
    chunks = desc.get("chunks")
    if not (isinstance(chunks, list) and 0 < len(chunks) <= 64 and sum(chunks) == len(payload)):
        raise ProtoError("bad weight chunks")
    mv, parts, off, left = memoryview(payload), [], 0, n
    for c in chunks:
        d = zlib.decompressobj()
        part = d.decompress(bytes(mv[off:off + c]), left)
        if d.unconsumed_tail or not d.eof:
            raise ProtoError("bad weight buffer")
        parts.append(part)
        off += c
        left -= len(part)
    b = b"".join(parts)
    if len(b) != n:
        raise ProtoError("bad weight buffer size")
    x = np.frombuffer(b, np.uint8)
    if w > 1:
        x = x.reshape(w, -1).T.reshape(-1)
    if desc["delta"]:
        if prev is None or prev.size != n:
            raise ProtoError("weight delta without base")
        x = (x.view(_UNS[w]) ^ prev.view(_UNS[w])).view(np.uint8)
    else:
        x = x.copy()
    if hashlib.sha256(x).hexdigest() != desc["sha"]:
        raise ProtoError("weight checksum mismatch")
    return x


def split_weights(raw, wspec):
    out, off = {}, 0
    for k, shape, dt in wspec:
        dt = np.dtype(dt)
        nb = int(np.prod(shape)) * dt.itemsize
        out[k] = raw[off : off + nb].view(dt).reshape(shape)
        off += nb
    if off != raw.size:
        raise ProtoError("weight size mismatch")
    return out
