# -*- coding: utf-8 -*-
"""Engine side of training-time search (M1). Search workers / helpers only; evaluation never uses this module.

Engine build: sts2-cli-v2s / v2ps (v2fe line + fork snapshot commands + CombatSolver teacher bridge). With no search
command sent these engines produce the same state stream as v2fe / v2pfe.

TeeEnv: the LIVE engine of a search worker. It is a plain Sts2Env (same commands, same runtime settings as every
  other worker's engine); it only records the commands of the current episode (start_run + every action sent) so the
  helper can rebuild the decision state.
SearchEnv: the helper's own engine ("sidecar"). It replays the live episode's commands to reach the decision, then
  (a) forks simulations: `fork` WITH reseed only, an OS-level fork whose child first resamples the player's
      information set (draw pile reshuffled, every run RNG stream + Chaotic reinitialised from the seed), so a
      simulation never sees the real hidden future; children talk over FIFO pairs (Port / Child) and accept only
      `action` commands; or
  (b) asks the CombatSolver for a determinized vote (`csd_plan`: k searches, each on a reshuffled draw pile with every
      reachable RNG reseeded, all restored afterwards; executes no game action).
  The sidecar is a normal (not forked) engine process: the solver's thread pool works there; it does not in a forked
  child (5/5 csd_plan calls in forked children hung or crashed).
Every child read has a deadline; a child that misses it is SIGKILLed and counted as stuck. Children are SIGKILLed on
close. The runtime settings fork needs (W^X off, no tiered JIT, no diagnostics IPC, non-concurrent GC) are set for
sidecar engines only (they slow normal play by ~25%).
"""

import json
import os
import select
import time

from sts2ai import env as E

FORK_ENV = {
    "DOTNET_EnableWriteXorExecute": "0",
    "DOTNET_TieredCompilation": "0",
    "DOTNET_EnableDiagnostics": "0",
    "DOTNET_gcConcurrent": "0",
}


def cpu_secs(pid):
    """utime + stime of a live process in seconds (None when gone)."""
    try:
        with open("/proc/%d/stat" % pid) as f:
            parts = f.read().rsplit(")", 1)[1].split()
        return (int(parts[11]) + int(parts[12])) / os.sysconf("SC_CLK_TCK")
    except (OSError, IndexError, ValueError):
        return None


class TeeEnv(E.Sts2Env):
    """Live engine of a search worker: Sts2Env that records the current episode's commands."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.ep_start, self.ep_log, self.ep_id = None, [], 0

    def reset(self, seed):
        self.ep_id += 1
        self.ep_start, self.ep_log = (self.character, self.ascension, str(seed)), []
        return super().reset(seed)

    def step(self, action):
        a = {"action": action["action"]}
        if action.get("args"):
            a["args"] = action["args"]
        self.ep_log.append(a)
        return super().step(action)


class SearchEnv(E.Sts2Env):
    """Helper sidecar engine: Sts2Env + reseeded `fork` into a FIFO pair + `csd_plan`."""

    def __init__(self, *a, csd_timeout=600.0, **k):
        super().__init__(*a, **k)
        self.csd_timeout = csd_timeout

    def _spawn(self):
        saved = {k: os.environ.get(k) for k in FORK_ENV}
        os.environ.update(FORK_ENV)  # Sts2Env._spawn copies os.environ into the engine environment
        try:
            super()._spawn()
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def _raw(self, cmd, timeout):
        """One extra command; any failure closes the engine (a late reply would desynchronise the stream)."""
        self.last_cmd = cmd
        t0, self.timeout = self.timeout, timeout
        try:
            self.proc.stdin.write(json.dumps(cmd) + "\n")
            self.proc.stdin.flush()
            return self._read()
        except (E.EngineError, OSError, ValueError, AttributeError):
            self.close()
            raise E.EngineError("engine lost during %s" % cmd.get("cmd"))
        finally:
            self.timeout = t0

    def fork_into(self, port, reseed):
        """Reseeded child at the current decision on FIFO pair `port`; returns Child (first reply via read())."""
        assert reseed is not None, "simulations run on reseeded forks only"
        try:
            r = self._raw({"cmd": "fork", "in": port.fi, "out": port.fo, "reseed": int(reseed)}, self.timeout)
        except E.EngineError:
            port.discard()
            raise
        if r.get("type") != "forked":
            port.discard()
            port.hub.stats["fork_fail"] += 1
            raise E.EngineError("fork failed: %r" % (r,))
        return port.attach(int(r["pid"]))

    def csd_plan(self, budget_ms, k, seed):
        return self._raw({"cmd": "csd_plan", "budget_ms": int(budget_ms), "k": int(k), "seed": int(seed)},
                         self.csd_timeout)


class Hub:
    """Helper-side bookkeeping: FIFO directory, timeouts, live children, counters."""

    def __init__(self, fifo_dir, child_timeout=5.0):
        os.makedirs(fifo_dir, exist_ok=True)
        self.dir, self.child_timeout = fifo_dir, child_timeout
        self.n = 0
        self.live = {}
        self.stats = {
            "forks": 0,
            "fork_fail": 0,
            "stuck": 0,
            "child_eof": 0,
            "child_cpu": 0.0,
        }

    def port(self, name=None):
        if name is None:
            self.n += 1
            name = "g%d" % self.n
        return Port(self, name)

    def kill_all(self):
        for ch in list(self.live.values()):
            ch.close()


class Port:
    """FIFO pair <dir>/<name>.i (child input) / .o (child output); the output's read end is opened at once so the
    child's open-for-write never blocks."""

    def __init__(self, hub, name):
        self.hub = hub
        self.fi = os.path.join(hub.dir, name + ".i")
        self.fo = os.path.join(hub.dir, name + ".o")
        for p in (self.fi, self.fo):
            try:
                os.unlink(p)
            except OSError:
                pass
            os.mkfifo(p)
        self.rfd = os.open(self.fo, os.O_RDONLY | os.O_NONBLOCK)

    def attach(self, pid):
        """Child pid has been forked into this port: open its input. Returns Child (first reply via read())."""
        hub = self.hub
        deadline = time.time() + hub.child_timeout
        while True:
            try:
                wfd = os.open(self.fi, os.O_WRONLY | os.O_NONBLOCK)
                break
            except OSError:
                if time.time() > deadline:
                    _kill(pid)
                    self.discard()
                    hub.stats["fork_fail"] += 1
                    hub.stats["stuck"] += 1
                    raise E.EngineError("child never opened its input")
                time.sleep(0.0005)
        os.set_blocking(wfd, True)
        ch = Child(hub, pid, wfd, self)
        hub.live[pid] = ch
        hub.stats["forks"] += 1
        return ch

    def discard(self):
        try:
            os.close(self.rfd)
        except OSError:
            pass
        for p in (self.fi, self.fo):
            try:
                os.unlink(p)
            except OSError:
                pass


def _kill(pid):
    try:
        os.kill(pid, 9)
    except OSError:
        pass


class Child:
    """One reseeded forked engine (a simulation). post() sends an action, poll()/read() collect the reply."""

    def __init__(self, hub, pid, wfd, port):
        self.hub, self.pid, self.wfd, self.port, self.rfd = (
            hub,
            pid,
            wfd,
            port,
            port.rfd,
        )
        self.buf = b""
        self.seen = False
        self.closed = False
        self.deadline = time.time() + hub.child_timeout

    def post(self, action):
        cmd = {"cmd": "action", "action": action["action"]}
        if action.get("args"):
            cmd["args"] = action["args"]
        self.deadline = time.time() + self.hub.child_timeout
        os.write(self.wfd, (json.dumps(cmd) + "\n").encode())

    def poll(self):
        """Non-blocking: next complete reply (dict) or None. EngineError on EOF / missed deadline (child killed;
        a missed deadline counts as stuck)."""
        while True:
            k = self.buf.find(b"\n")
            while k >= 0:
                line, self.buf = self.buf[:k], self.buf[k + 1 :]
                if line.startswith(b"{"):
                    return json.loads(line)
                k = self.buf.find(b"\n")
            try:
                chunk = os.read(self.rfd, 1 << 20)
            except BlockingIOError:
                chunk = None
            if chunk:
                self.seen = True
                self.buf += chunk
                continue
            if chunk == b"" and self.seen:
                self.hub.stats["child_eof"] += 1
                self.close()
                raise E.EngineError("eof")
            if time.time() > self.deadline:
                self.hub.stats["stuck"] += 1
                self.close()
                raise E.EngineError("timeout")
            if chunk == b"":  # the child has not opened its output yet
                time.sleep(0.0003)
            return None

    def read(self):
        while True:
            r = self.poll()
            if r is not None:
                return r
            select.select([self.rfd], [], [], 0.02)

    def step(self, action):
        self.post(action)
        return self.read()

    def cpu(self):
        return cpu_secs(self.pid)

    def close(self):
        """SIGKILL (needs no code in the child; a child was once seen stuck in a futex wait after its last reply).
        Its parent engine reaps it at its next fork; init does after that engine exits."""
        if self.closed:
            return
        self.closed = True
        self.hub.live.pop(self.pid, None)
        c = cpu_secs(self.pid)
        if c:
            self.hub.stats["child_cpu"] += c
        _kill(self.pid)
        try:
            os.close(self.wfd)
        except OSError:
            pass
        self.port.discard()
