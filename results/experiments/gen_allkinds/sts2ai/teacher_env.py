# -*- coding: utf-8 -*-
"""TeacherEnv: Sts2Env on the teacher-enabled host (sts2-cli-teacher).

Adds two commands on top of Sts2Env's whitelist: `teacher_action`, which asks the
in-process CombatSolver for the next combat action without executing anything, and `get_map` (get_map()),
a read-only query of the current act map (node types, links, visited / current node, boss: what the in-game
map screen shows; RunSimulator.GetFullMap only reads the run state). Neither can rewind, fork or alter a run.
env.py (and its whitelist) is left untouched.
"""

import json
import os
import queue
import subprocess
import threading

from sts2ai.env import DOTNET, EngineError, ForbiddenCommand, Sts2Env

TEACHER_ROOT = os.environ.get("STS2_TEACHER_CLI_ROOT", "/sts2_ai/sts2-cli-teacher")
TEACHER_DLL = os.path.join(
    TEACHER_ROOT, "src", "Sts2Headless", "bin", "Release", "net9.0", "Sts2Headless.dll"
)


class TeacherEnv(Sts2Env):
    def __init__(self, *args, stderr_path=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.stderr_path = stderr_path
        self._stderr_f = None

    def _spawn(self):
        env = dict(os.environ)
        env["STS2_CLI_ROOT"] = TEACHER_ROOT
        env["DOTNET_ROOT"] = os.path.dirname(DOTNET)
        env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
        env["DOTNET_gcServer"] = "0"
        env["DOTNET_TieredPGO"] = "0"
        if self.stderr_path:
            self._stderr_f = open(self.stderr_path, "a")
        self.proc = subprocess.Popen(
            [DOTNET, TEACHER_DLL],
            cwd=TEACHER_ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self._stderr_f or subprocess.DEVNULL,
            text=True,
            bufsize=1,
            preexec_fn=lambda: os.nice(int(os.environ.get("STS2_TEACHER_NICE", "19"))),
        )
        self._q = queue.Queue()
        out, q = self.proc.stdout, self._q

        def pump():
            for line in out:
                q.put(line)
            q.put(None)

        threading.Thread(target=pump, daemon=True).start()
        ready = self._read()
        if ready.get("type") != "ready":
            raise EngineError("bad init: %r" % (ready,))
        self.ready_info = ready

    def _send(self, cmd):
        if cmd.get("cmd") in ("teacher_action", "get_map"):
            self.proc.stdin.write(json.dumps(cmd) + "\n")
            self.proc.stdin.flush()
            return self._read()
        return super()._send(cmd)

    def teacher_action(self, budget_ms=3000, reset=False):
        cmd = {"cmd": "teacher_action", "budget_ms": int(budget_ms)}
        if reset:
            cmd["reset"] = True
        return self._send(cmd)

    def get_map(self):
        """The engine's map answer ({"type": "map", "rows", "boss", "current_coord"}) or an error dict."""
        return self._send({"cmd": "get_map"})

    def close(self):
        super().close()
        if self._stderr_f is not None:
            self._stderr_f.close()
            self._stderr_f = None


__all__ = ["TeacherEnv", "EngineError", "ForbiddenCommand"]
