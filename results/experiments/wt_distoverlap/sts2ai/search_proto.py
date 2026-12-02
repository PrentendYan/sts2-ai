# -*- coding: utf-8 -*-
"""Training-time combat search study (prototype, not used by the trainer or by evaluation).

Engine: sts2-cli-srch (sts2-cli-v2fd + SearchBridge.cs): `fork` forks the engine process at the current
decision; the child talks over two FIFOs. With `reseed`, the child first resamples the player's
information set (draw pile reshuffled, every RunRngSet stream reinitialised), so simulations see a future
drawn from what the player knows, never the real one. `debug_hidden` (true draw order / rng state) is used
only by the study's checks, never by a policy or a search.

Policy: v2 checkpoint (model2.Net2 + obs2.encode2), greedy, CPU.
"""

import json
import os
import queue
import random
import select
import subprocess
import tempfile
import threading
import time

os.environ.setdefault("STS2_CLI_ROOT", "/sts2_ai/sts2-cli-srch")
os.environ["STS2_V2_STATE"] = "1"
os.environ.setdefault("STS2_COMPACT_STATE", "1")

import numpy as np  # noqa: E402
import torch  # noqa: E402

import sts2ai.env as E  # noqa: E402
from sts2ai.actions import legal_actions  # noqa: E402
from sts2ai.model2 import Net2, load2  # noqa: E402
from sts2ai.obs2 import OBS_KEYS2, encode2  # noqa: E402

SRCH_ROOT = os.environ["STS2_CLI_ROOT"]
SRCH_DLL = os.path.join(
    SRCH_ROOT, "src", "Sts2Headless", "bin", "Release", "net9.0", "Sts2Headless.dll"
)
COMBAT_ROOMS = ("Monster", "Elite", "Boss")


def cpu_secs(pid):
    """utime + stime of a process in seconds (None when gone)."""
    try:
        with open("/proc/%d/stat" % pid) as f:
            parts = f.read().rsplit(")", 1)[1].split()
        return (int(parts[11]) + int(parts[12])) / os.sysconf("SC_CLK_TCK")
    except (OSError, IndexError, ValueError):
        return None


class SrchEnv(E.Sts2Env):
    """Sts2Env on the study engine; adds fork (training-side tool) on top of start_run / action."""

    EXTRA = frozenset({"fork", "debug_hidden"})

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fifo_dir = tempfile.mkdtemp(prefix="srch_", dir="/tmp")
        self.n_fork = 0

    stderr_path = os.environ.get("STS2_SRCH_STDERR")

    def _spawn(self):
        env = dict(os.environ)
        env["DOTNET_ROOT"] = os.path.dirname(E.DOTNET)
        env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
        env["DOTNET_gcServer"] = "0"
        env["DOTNET_TieredPGO"] = "0"
        # fewer runtime threads at fork time: no diagnostics server / debugger pipe, no background GC
        env.setdefault("DOTNET_EnableDiagnostics", "0")
        env.setdefault("DOTNET_gcConcurrent", "0")
        # W^X double-maps JIT code memory with MAP_SHARED: a forked child that JITs a method would write
        # into code pages the parent also uses (observed: parent SIGSEGV). Private RWX pages are COW.
        env.setdefault("DOTNET_EnableWriteXorExecute", "0")
        # no background tier-up JIT thread that could hold the JIT lock at fork time
        env.setdefault("DOTNET_TieredCompilation", os.environ.get("STS2_SRCH_TC", "0"))
        err = open(self.stderr_path, "a") if self.stderr_path else subprocess.DEVNULL
        self.proc = subprocess.Popen(
            [E.DOTNET, SRCH_DLL],
            cwd=SRCH_ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=err,
            text=True,
            bufsize=1,
            preexec_fn=lambda: os.nice(int(os.environ.get("STS2_SRCH_NICE", "19"))),
        )
        self._q = queue.Queue()
        out, q = self.proc.stdout, self._q

        def pump():
            for line in out:
                q.put(line)
            q.put(None)

        threading.Thread(target=pump, daemon=True).start()
        self.last_cmd = {"cmd": "spawn"}
        ready = self._read()
        if ready.get("type") != "ready":
            raise E.EngineError("bad init: %r" % (ready,))

    def _send(self, cmd):
        if cmd.get("cmd") in self.EXTRA:
            self.last_cmd = cmd
            self.proc.stdin.write(json.dumps(cmd) + "\n")
            self.proc.stdin.flush()
            return self._read()
        return super()._send(cmd)

    def hidden(self):
        return self._send({"cmd": "debug_hidden"})

    def fork(self, reseed=None, timeout=30.0, wait_first=True):
        return fork_from(self, reseed, timeout, wait_first)


_FIFO_LOCK = threading.Lock()


def fork_from(src, reseed, timeout, wait_first=True):
    """Fork the engine behind src (SrchEnv or Child); returns (Child, first state)."""
    root = src if isinstance(src, SrchEnv) else src.root
    with _FIFO_LOCK:  # several threads may fork children of the same root engine
        root.n_fork += 1
        n = root.n_fork
    fi = os.path.join(root.fifo_dir, "i%d" % n)
    fo = os.path.join(root.fifo_dir, "o%d" % n)
    os.mkfifo(fi)
    os.mkfifo(fo)
    rfd = os.open(fo, os.O_RDONLY | os.O_NONBLOCK)
    t0 = time.perf_counter()
    cmd = {"cmd": "fork", "in": fi, "out": fo}
    if reseed is not None:
        cmd["reseed"] = int(reseed)
    r = src._send(cmd)
    if r.get("type") != "forked":
        os.close(rfd)
        for p in (fi, fo):
            os.unlink(p)
        raise E.EngineError("fork failed: %r" % (r,))
    root.last_fork_pid = r["pid"]
    deadline = time.time() + timeout
    while True:
        try:
            wfd = os.open(fi, os.O_WRONLY | os.O_NONBLOCK)
            break
        except OSError:
            if time.time() > deadline:
                os.close(rfd)
                try:
                    os.kill(r["pid"], 9)
                except OSError:
                    pass
                for p in (fi, fo):
                    os.unlink(p)
                raise E.EngineError("child never opened its input")
            time.sleep(0.0005)
    os.set_blocking(wfd, True)
    ch = Child(root, r["pid"], wfd, rfd, fi, fo, timeout)
    if not wait_first:  # the caller reads the child's first state (its decision state) as a normal reply
        ch.fork_us = r.get("fork_us")
        return ch, None
    st = ch._read()
    ch.t_fork = time.perf_counter() - t0
    ch.fork_us = r.get("fork_us")
    return ch, st


class Child:
    """One forked engine (a simulation). Same step() interface as Sts2Env."""

    def __init__(self, root, pid, wfd, rfd, fi, fo, timeout):
        self.root, self.pid, self.wfd, self.rfd = root, pid, wfd, rfd
        self.fi, self.fo, self.timeout = fi, fo, timeout
        self.buf = b""
        self.seen = False
        self.closed = False

    def _read(self):
        deadline = time.time() + self.timeout
        while True:
            k = self.buf.find(b"\n")
            while k >= 0:
                line, self.buf = self.buf[:k], self.buf[k + 1 :]
                if line.startswith(b"{"):
                    return json.loads(line)
                k = self.buf.find(b"\n")
            left = deadline - time.time()
            if left <= 0:
                raise E.EngineError("timeout")
            rr, _, _ = select.select([self.rfd], [], [], min(left, 0.05))
            if not rr:
                continue
            chunk = os.read(self.rfd, 1 << 20)
            if chunk:
                self.seen = True
                self.buf += chunk
            elif self.seen:
                raise E.EngineError("eof")
            else:
                time.sleep(0.0005)

    def _send(self, cmd):
        os.write(self.wfd, (json.dumps(cmd) + "\n").encode())
        return self._read()

    def step(self, action):
        self.post(action)
        return self._read()

    def post(self, action):
        """Send an action without waiting (lockstep stepping of several children); reply via _read()."""
        cmd = {"cmd": "action", "action": action["action"]}
        if action.get("args"):
            cmd["args"] = action["args"]
        os.write(self.wfd, (json.dumps(cmd) + "\n").encode())

    def hidden(self):
        return self._send({"cmd": "debug_hidden"})

    def fork(self, reseed=None, timeout=30.0, wait_first=True):
        return fork_from(self, reseed, timeout, wait_first)

    def close(self):
        if self.closed:
            return
        self.closed = True
        # SIGKILL instead of the "exit" command: needs no code (no JIT, no lock) in the child; one child
        # was seen stuck in a futex wait after its last reply (1 in ~2e4 forks, cause unverified).
        # The engine that forked it reaps it at its next fork.
        try:
            os.kill(self.pid, 9)
        except OSError:
            pass
        for fd in (self.wfd, self.rfd):
            try:
                os.close(fd)
            except OSError:
                pass
        for p in (self.fi, self.fo):
            try:
                os.unlink(p)
            except OSError:
                pass


class Policy:
    """Greedy v2 policy on the CPU, batched."""

    def __init__(self, ckpt, threads=1):
        torch.set_num_threads(threads)
        ck = torch.load(ckpt, map_location="cpu", weights_only=False)
        self.net = Net2(**ck["cfg"]) if "cfg" in ck else Net2()
        load2(self.net, ck["net"])
        self.net.train(False)
        self.iter = ck.get("iter")
        self.n_calls = self.n_rows = 0
        self.secs = 0.0

    @torch.no_grad()
    def __call__(self, items, asc):
        """items: list of (state, acts). Returns list of (logits np.array over acts, value)."""
        t0 = time.perf_counter()
        obs = [encode2(st, acts, asc) for st, acts in items]
        x = [torch.from_numpy(np.stack([o[k] for o in obs])) for k in OBS_KEYS2]
        logits, v = self.net(*x)
        out = []
        for i, (_, acts) in enumerate(items):
            out.append((logits[i, : len(acts)].float().numpy(), float(v[i])))
        self.n_calls += 1
        self.n_rows += len(items)
        self.secs += time.perf_counter() - t0
        return out


def in_combat(st):
    d = st.get("decision")
    if d == "combat_play":
        return True
    if (
        d == "card_select"
        and (st.get("context") or {}).get("room_type") in COMBAT_ROOMS
    ):
        return True
    return False


def hp(st):
    return int((st.get("player") or {}).get("hp") or 0)


def enemy_hp(st):
    return sum(max(int(e.get("hp") or 0), 0) for e in st.get("enemies") or [])


class Driver:
    """Plays one engine (SrchEnv or Child) with the greedy policy, Actor-style guards."""

    def __init__(self, env, pol, asc, rng_seed=0):
        self.env, self.pol, self.asc = env, pol, asc
        self.rng = random.Random(rng_seed)
        self.banned, self.noop_ban, self.last_key, self.repeat = [], [], None, 0
        self.steps = 0
        self.step_secs = []

    def acts(self, st):
        a = [x for x in legal_actions(st, self.rng) if x not in self.banned]
        if len(a) > 1 and self.noop_ban:
            a = [x for x in a if x not in self.noop_ban] or a
        return a

    def apply(self, st, a):
        """Send a; returns next state (st itself when the engine rejected a)."""
        t0 = time.perf_counter()
        nxt = self.env.step(a)
        self.step_secs.append(time.perf_counter() - t0)
        return self.absorb(st, a, nxt)

    def absorb(self, st, a, nxt):
        """Guard bookkeeping for reply nxt to action a sent in state st (as apply)."""
        if nxt.get("type") == "error":
            self.banned.append(a)
            return st, True
        self.banned = []
        self.steps += 1
        key = (
            st.get("decision"),
            nxt.get("decision"),
            hp(nxt),
            nxt.get("energy"),
            len(nxt.get("hand") or []),
            enemy_hp(nxt),
            nxt.get("round"),
            (nxt.get("player") or {}).get("block"),
            nxt.get("draw_pile_count"),
        )
        self.repeat = self.repeat + 1 if key == self.last_key else 0
        self.last_key = key
        self.noop_ban = self.noop_ban + [a] if self.repeat >= 1 else []
        return nxt, False


def play_greedy(drv, st, stop, max_steps=3000):
    """Greedy policy until stop(st) is true (or game over / errors). Returns final state."""
    for _ in range(max_steps):
        if st.get("decision") == "game_over" or stop(st):
            return st
        acts = drv.acts(st)
        if not acts or len(drv.banned) > 30 or drv.repeat >= 20:
            return st
        if len(acts) == 1:
            a = acts[0]
        else:
            lg, _ = drv.pol([(st, acts)], drv.asc)[0]
            a = acts[int(np.argmax(lg))]
        st, _ = drv.apply(st, a)
    return st
