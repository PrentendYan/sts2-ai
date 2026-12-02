# -*- coding: utf-8 -*-
"""Sts2Env: one sts2-cli headless process per env.

Anti-SL boundary: only `start_run` and `action` may be sent to the engine.
load_save / write_continue_save / set_draw_order / set_player / enter_room / get_map
are rejected here, so no agent or eval code can reach them.

One exception, off by default: STS2_FAST_REPLAY=1 enables replay_prefix(), used only by ppo.Restarts (training
restarts, never evaluation) to re-play a recorded action prefix in one round trip right after a fresh start_run. The
engine (sts2-cli-v2pff-fool-fp, started with STS2_REPLAY_PREFIX=1) accepts it only as the first command after a
successful start_run, so it plays forward from a new run exactly like the same actions sent one by one; it cannot
rewind or fork a run in progress. STS2_FAST_REPLAY_LITE=1 also skips building intermediate combat states.
"""
import json
import os
import queue
import subprocess
import threading

DOTNET = os.environ.get("STS2_DOTNET", "/.dotnet/dotnet")
CLI_ROOT = os.environ.get("STS2_CLI_ROOT", "/sts2_ai/sts2-cli")
HEADLESS_DLL = os.path.join(CLI_ROOT, "src", "Sts2Headless", "bin", "Release", "net9.0", "Sts2Headless.dll")

ALLOWED_CMDS = frozenset({"start_run", "action"})
ALLOWED_ACTIONS = frozenset({
    "select_map_node", "play_card", "end_turn", "choose_option", "select_card_reward",
    "skip_card_reward", "buy_card", "buy_relic", "buy_potion", "remove_card", "select_bundle",
    "select_cards", "skip_select", "use_potion", "discard_potion", "leave_room", "proceed",
    "crystal_click",
})


FAST_REPLAY = os.environ.get("STS2_FAST_REPLAY") == "1"
FAST_REPLAY_LITE = os.environ.get("STS2_FAST_REPLAY_LITE") == "1"


class ForbiddenCommand(Exception):
    pass


class EngineError(Exception):
    pass


class Sts2Env:
    def __init__(self, character="Ironclad", ascension=0, timeout=60.0, reuse_runs=1):
        self.character = character
        self.ascension = ascension
        self.timeout = timeout
        self.reuse_runs = reuse_runs
        self._runs_in_proc = 0
        self.proc = None
        self._q = None
        self.resets = 0
        self.steps = 0
        self._fresh = False  # True right after a successful start_run (replay_prefix allowed once)
        self.last_cmd = None  # last command sent (or {"cmd": "spawn"} while waiting for "ready"); abnormal-end logs

    def _spawn(self):
        env = dict(os.environ)
        env["DOTNET_ROOT"] = os.path.dirname(DOTNET)
        env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
        env["DOTNET_gcServer"] = "0"
        env["DOTNET_TieredPGO"] = "0"
        if FAST_REPLAY:
            env["STS2_REPLAY_PREFIX"] = "1"
        self.proc = subprocess.Popen(
            [DOTNET, HEADLESS_DLL], cwd=CLI_ROOT, env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, bufsize=1, preexec_fn=lambda: os.nice(19),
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
            raise EngineError("bad init: %r" % (ready,))

    def _read(self):
        while True:
            try:
                line = self._q.get(timeout=self.timeout)
            except queue.Empty:
                raise EngineError("timeout")
            if line is None:
                raise EngineError("eof")
            if line.startswith("{"):
                return json.loads(line)

    def _send(self, cmd):
        name = cmd.get("cmd")
        if name not in ALLOWED_CMDS:
            raise ForbiddenCommand(name)
        if name == "action" and cmd.get("action") not in ALLOWED_ACTIONS:
            raise ForbiddenCommand(cmd.get("action"))
        self.last_cmd = cmd
        self.proc.stdin.write(json.dumps(cmd) + "\n")
        self.proc.stdin.flush()
        return self._read()

    def reset(self, seed):
        """Start a fresh run. One process per run keeps runs independent."""
        if self.proc is None or self.proc.poll() is not None or self._runs_in_proc >= self.reuse_runs:
            self.close()
            self._spawn()
            self._runs_in_proc = 0
        self._runs_in_proc += 1
        self.resets += 1
        self._fresh = False
        st = self._send({"cmd": "start_run", "character": self.character,
                         "ascension": self.ascension, "seed": str(seed)})
        self._fresh = st.get("type") != "error"
        return st

    def step(self, action):
        self._fresh = False
        self.steps += 1
        cmd = {"cmd": "action", "action": action["action"]}
        if action.get("args"):
            cmd["args"] = action["args"]
        return self._send(cmd)

    def replay_prefix(self, actions):
        """Training restarts only (see module doc): the actions, played from the fresh run of the last reset(), in one
        command. Returns (per-action error flags, last non-error state or None). Same result as step() per action."""
        if not FAST_REPLAY or not self._fresh:
            raise ForbiddenCommand("replay_prefix")
        self._fresh = False
        acts = [{"action": a["action"], "args": a["args"]} if a.get("args") else {"action": a["action"]} for a in actions]
        self.last_cmd = {"cmd": "replay_prefix", "n": len(acts)}
        self.steps += len(acts)
        self.proc.stdin.write(json.dumps({"cmd": "replay_prefix", "actions": acts, "lite": FAST_REPLAY_LITE}) + "\n")
        self.proc.stdin.flush()
        r = self._read()
        if r.get("type") != "replay_result":
            raise EngineError("replay_prefix: %s" % str(r.get("message"))[:120])
        return r["errors"], r["state"]

    def close(self):
        if self.proc is None:
            return
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        # The engine holds no state worth a graceful shutdown; SIGTERM is often ignored for seconds,
        # which used to block the worker for 5 s per respawn and leave a zombie behind.
        try:
            self.proc.kill()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=3)
        except Exception:
            pass
        self.proc = None
