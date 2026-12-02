# -*- coding: utf-8 -*-
"""One-shot authenticated file transfer over the single inbound path of the two-machine setup (the remote machine
connects out to the learner machine's port proxy). Either direction: the listener receives (--recv OUT) or
serves (--send FILE); the connecting side does the opposite. Mutual HMAC auth with the shared token file
(dist_proto.get_token), peer address allowlist on the listener, JSON header {size, sha256} + raw bytes only; the
receiver writes OUT.part, checks size and sha256, then renames to OUT (never overwrites an existing OUT).

  listener:  python -m sts2ai.dist_xfer listen --bind <bind ip> --peer <peer ip> --recv runs/x/ckpt_latest.pt
  connector: python -m sts2ai.dist_xfer connect --host <learner ip> --send runs/y/ckpt_it09450.pt
Exit code 0 only when the file arrived intact (both sides print XFER_OK <sha256> <bytes>).
"""

import argparse
import hashlib
import os
import secrets
import socket
import sys
import time

from sts2ai import dist_proto as D

CHUNK = 1 << 20
MAX_SIZE = 4 << 30


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def _send_file(s, path):
    size, sha = os.path.getsize(path), _sha(path)
    D.send_frame(s, D.SLOT, {"size": size, "sha256": sha})
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            s.sendall(b)
    _, h, _, _, _ = D.recv_frame(s, 1 << 12, 0, {D.DONE, D.REFUSE})
    if h.get("sha256") != sha or h.get("size") != size:
        raise SystemExit("XFER_FAIL receiver reported %r" % (h,))
    return sha, size


def _recv_file(s, out):
    _, h, _, _, _ = D.recv_frame(s, 1 << 12, 0, {D.SLOT})
    size, sha = h.get("size"), h.get("sha256")
    if not (isinstance(size, int) and 0 <= size <= MAX_SIZE and isinstance(sha, str) and len(sha) == 64):
        raise SystemExit("XFER_FAIL bad header")
    part, got, hh = out + ".part", 0, hashlib.sha256()
    with open(part, "wb") as f:
        while got < size:
            b = s.recv(min(CHUNK, size - got))
            if not b:
                raise SystemExit("XFER_FAIL connection closed at %d/%d bytes" % (got, size))
            f.write(b)
            hh.update(b)
            got += len(b)
        f.flush()
        os.fsync(f.fileno())
    if hh.hexdigest() != sha:
        os.remove(part)
        D.send_frame(s, D.REFUSE, {"why": "sha256 mismatch"})
        raise SystemExit("XFER_FAIL sha256 mismatch")
    if os.path.exists(out):
        D.send_frame(s, D.REFUSE, {"why": "target exists"})
        raise SystemExit("XFER_FAIL %s exists (left %s)" % (out, part))
    os.replace(part, out)
    D.send_frame(s, D.DONE, {"size": size, "sha256": sha})
    return sha, size


def main():
    ap = argparse.ArgumentParser(prog="dist_xfer")
    ap.add_argument("role", choices=["listen", "connect"])
    ap.add_argument("--bind", default="")
    ap.add_argument("--host", default="")
    ap.add_argument("--port", type=int, default=29500)
    ap.add_argument("--peer", default="", help="listener: allowed source addresses (comma list)")
    ap.add_argument("--send", default="")
    ap.add_argument("--recv", default="")
    ap.add_argument("--timeout", type=float, default=600.0, help="listener: s to wait for the connection")
    ap.add_argument("--token_file", default=D.TOKEN_FILE)
    a = ap.parse_args()
    if bool(a.send) == bool(a.recv):
        raise SystemExit("give exactly one of --send FILE / --recv OUT")
    if a.recv and os.path.exists(a.recv):
        raise SystemExit("XFER_FAIL %s exists" % a.recv)
    tok = D.get_token(a.token_file)
    mode = "send" if a.send else "recv"
    t0 = time.time()
    if a.role == "listen":
        peers = {x for x in a.peer.split(",") if x} | {"127.0.0.1"}
        ls = socket.socket()
        ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        ls.bind((a.bind, a.port))
        ls.listen(1)
        end = time.time() + a.timeout
        while True:
            ls.settimeout(max(end - time.time(), 0.1))
            try:
                s, addr = ls.accept()
            except socket.timeout:
                raise SystemExit("XFER_FAIL no connection within %.0fs" % a.timeout)
            if addr[0] not in peers:
                print("XFER refused %s" % addr[0], flush=True)
                s.close()
                continue
            try:
                s.settimeout(60)
                D.tune(s)
                n = secrets.token_hex(16)
                D.send_frame(s, D.CHAL, {"nonce": n, "mode": mode})
                _, h, _, _, _ = D.recv_frame(s, 1 << 12, 0, {D.AUTH})
                if not D.mac_ok(tok, n, "xfer-client", h.get("mac")) or not isinstance(h.get("nonce"), str):
                    raise D.ProtoError("bad token")
                D.send_frame(s, D.AUTH, {"mac": D.mac(tok, h["nonce"], "xfer-server")})
                break
            except Exception as e:
                print("XFER rejected %s: %s" % (addr[0], e), flush=True)
                s.close()
        ls.close()
    else:
        s = socket.create_connection((a.host, a.port), timeout=30)
        s.settimeout(60)
        D.tune(s)
        _, h, _, _, _ = D.recv_frame(s, 1 << 12, 0, {D.CHAL})
        if h.get("mode") == mode:
            raise SystemExit("XFER_FAIL both sides want to %s" % mode)
        n = secrets.token_hex(16)
        D.send_frame(s, D.AUTH, {"mac": D.mac(tok, h["nonce"], "xfer-client"), "nonce": n})
        _, h2, _, _, _ = D.recv_frame(s, 1 << 12, 0, {D.AUTH})
        if not D.mac_ok(tok, n, "xfer-server", h2.get("mac")):
            raise SystemExit("XFER_FAIL listener failed authentication")
    sha, size = _send_file(s, a.send) if a.send else _recv_file(s, a.recv)
    s.close()
    dt = time.time() - t0
    print("XFER_OK %s %d bytes %.1fs" % (sha, size, dt), flush=True)


if __name__ == "__main__":
    sys.exit(main())
