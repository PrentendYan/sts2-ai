# -*- coding: utf-8 -*-
"""Engine patch for the training-time fast replay of restart prefixes (applied to a COPY of sts2-cli-v2pff-fool).

usage: python3 fast_replay.py <engine_dir>/src/Sts2Headless

Adds the host command {"cmd": "replay_prefix", "actions": [{"action": .., "args": {..}}, ...], "lite": bool}:
  - accepted only when the engine process was started with STS2_REPLAY_PREFIX=1 AND the previous command was a
    successful start_run (a fresh run, nothing played yet); any other command clears that state, so it can never be
    used on a run in progress (no rewinding / forking: it only plays actions forward from the start of a new run);
  - plays the actions exactly as if they had arrived one per line (same handler, same nested-prompt handling), but
    serialises the replies (as WriteLine would) but records them instead of writing them; returns ONE line
    {"type": "replay_result", "errors": [bool per action], "state": <last non-error reply or null>};
  - if the prefix ends while a nested prompt (mid-command card reward / selection / bundle) waits for its answer,
    the replay_result is written at that point and the prompt reads stdin as usual (same engine state as step-by-step);
  - lite=true: intermediate combat_play replies are not built (stub {"type","decision"}; the one side effect of the
    builder, the last-known-HP bookkeeping, is kept); the reply to the last action is always built in full.
Nothing changes when the command is not sent.
"""

import os
import sys

d = sys.argv[1]
p = os.path.join(d, "Program.cs")
s = open(p).read()


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:80], s.count(a))
    s = s.replace(a, b)


# all stdin reads go through ReadCmd (replay queue first)
rep(
    "while ((line = Console.ReadLine()) != null)",
    "while ((line = ReadCmd()) != null)",
    4,
)
# replies of the main loop go through Emit (recorded during a replay)
rep(
    """            if (result != null)
            {
                WriteLine(result);
                if (result.TryGetValue("type", out var resultTypeObj) &&""",
    """            if (result != null)
            {
                Emit(result);
                if (result.TryGetValue("type", out var resultTypeObj) &&""",
)
# nested prompts write their prompt / error replies through Emit as well
s = s.replace("        WriteLine(prompt);\n", "        Emit(prompt);\n")
s = s.replace(
    'WriteLine(new Dictionary<string, object?> { ["type"] = "error"',
    'Emit(new Dictionary<string, object?> { ["type"] = "error"',
)
rep(
    """    static Dictionary<string, object?>? HandleCommand(RunSimulator sim, JsonElement cmd)
    {
        var cmdType = cmd.GetProperty("cmd").GetString() ?? "";
        switch (cmdType)
        {
            case "start_run":""",
    """    // ---- fast replay of a recorded prefix from a fresh start_run (training restarts only; see replay_prefix)
    static readonly bool ReplayAllowed = Environment.GetEnvironmentVariable("STS2_REPLAY_PREFIX") == "1";
    static bool _freshRun;  // the previous command was a successful start_run
    static Queue<string>? _replayIn;
    static RunSimulator? _replaySim;
    static bool _replayStarted;
    static List<Dictionary<string, object?>>? _replayOut;

    static string? ReadCmd()
    {
        if (_replayIn != null)
        {
            if (_replayIn.Count > 0)
            {
                // Step-by-step, the engine idles on stdin between commands and background work started by the
                // previous command finishes meanwhile; wait for the same (thread pool idle, capped) before the next one.
                if (_replayStarted) _replaySim?.ReplayGap();
                _replayStarted = true;
                var l = _replayIn.Dequeue();
                if (_replayIn.Count == 0) RunSimulator.ReplayLite = false;  // the last action's reply is built in full
                return l;
            }
            FinishReplay();  // prefix exhausted inside a nested prompt: report now, the prompt then reads stdin
        }
        return Console.ReadLine();
    }

    static void Emit(Dictionary<string, object?> data)
    {
        if (_replayOut != null)
        {
            // Serialised and discarded exactly as WriteLine would: building a reply can leave lazily evaluated parts
            // whose evaluation (at serialisation) runs game code; skipping it changed later play in tests.
            if (RunSimulator.CompactState) StripDescriptions(data);
            JsonSerializer.Serialize(data, JsonOpts);
            _replayOut.Add(data);
        }
        else WriteLine(data);
    }

    static void FinishReplay()
    {
        var outs = _replayOut!;
        _replayIn = null;
        _replayOut = null;
        RunSimulator.ReplayLite = false;
        Dictionary<string, object?>? last = null;
        var errs = new List<bool>();
        foreach (var r in outs)
        {
            var isErr = r.TryGetValue("type", out var t) && string.Equals(t as string, "error", StringComparison.Ordinal);
            errs.Add(isErr);
            if (!isErr) last = r;
        }
        WriteLine(new Dictionary<string, object?> { ["type"] = "replay_result", ["errors"] = errs, ["state"] = last });
    }

    static Dictionary<string, object?>? ReplayPrefix(RunSimulator sim, JsonElement cmd)
    {
        if (!ReplayAllowed || !_freshRun || _replayIn != null)
            return new Dictionary<string, object?> { ["type"] = "error", ["message"] = "replay_prefix: only right after start_run, with STS2_REPLAY_PREFIX=1" };
        _freshRun = false;
        var q = new Queue<string>();  // built completely before the replay state is entered (a bad command leaves none)
        foreach (var a in cmd.GetProperty("actions").EnumerateArray())
        {
            var o = new Dictionary<string, object?> { ["cmd"] = "action", ["action"] = a.GetProperty("action").GetString() };
            if (a.TryGetProperty("args", out var ar)) o["args"] = ar;
            q.Enqueue(JsonSerializer.Serialize(o));
        }
        var lite = cmd.TryGetProperty("lite", out var lt) && lt.ValueKind == JsonValueKind.True && q.Count > 1;
        if (q.Count == 0)
            return new Dictionary<string, object?> { ["type"] = "replay_result", ["errors"] = new List<bool>(), ["state"] = null };
        _replaySim = sim;
        _replayStarted = false;
        _replayIn = q;
        _replayOut = new List<Dictionary<string, object?>>();
        RunSimulator.ReplayLite = lite;
        string? line;
        while (_replayIn != null && (line = ReadCmd()) != null)
        {
            Dictionary<string, object?>? result;
            try
            {
                result = HandleCommand(sim, JsonSerializer.Deserialize<JsonElement>(line));
            }
            catch (Exception ex)
            {
                result = new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"{ex.GetType().Name}: {ex.Message}" };
            }
            if (result != null) Emit(result);
        }
        if (_replayOut != null) FinishReplay();  // normal end: one replay_result line
        else if (_replayIn == null) { }  // already reported from inside a nested prompt
        return null;  // the reply (replay_result, or the late reply of an interrupted command) is already written
    }

    static Dictionary<string, object?>? HandleCommand(RunSimulator sim, JsonElement cmd)
    {
        var cmdType = cmd.GetProperty("cmd").GetString() ?? "";
        if (cmdType == "replay_prefix") return ReplayPrefix(sim, cmd);
        var fresh = false;
        try
        {
            if (cmdType == "start_run")
            {
                var r0 = HandleCommandInner(sim, cmd, cmdType);
                fresh = r0 != null && !(r0.TryGetValue("type", out var t0) && string.Equals(t0 as string, "error", StringComparison.Ordinal));
                return r0;
            }
            return HandleCommandInner(sim, cmd, cmdType);
        }
        finally
        {
            _freshRun = fresh;
        }
    }

    static Dictionary<string, object?>? HandleCommandInner(RunSimulator sim, JsonElement cmd, string cmdType)
    {
        switch (cmdType)
        {
            case "start_run":""",
)
open(p, "w").write(s)

p = os.path.join(d, "RunSimulator.cs")
s = open(p).read()
rep(
    """    internal static readonly bool CompactState = Environment.GetEnvironmentVariable("STS2_COMPACT_STATE") == "1";""",
    """    internal static readonly bool CompactState = Environment.GetEnvironmentVariable("STS2_COMPACT_STATE") == "1";
    /// <summary>Set only inside replay_prefix with lite=true, never for the last replayed action.</summary>
    internal static bool ReplayLite;

    /// <summary>replay_prefix: between two replayed commands, wait until the thread pool is idle (max 200 ms), as the
    /// idle time on stdin allows when the commands arrive one by one. Does not pump the sync context.</summary>
    internal void ReplayGap()
    {
        var deadline = Environment.TickCount64 + 200;
        while (Environment.TickCount64 < deadline)
        {
            if (ThreadPool.PendingWorkItemCount == 0)
            {
                ThreadPool.GetMaxThreads(out var mx, out _);
                ThreadPool.GetAvailableThreads(out var fr, out _);
                if (mx - fr == 0) return;
            }
            Thread.Sleep(1);
        }
    }""",
)
rep(
    """    private Dictionary<string, object?> CombatPlayState(Player player)
    {
""",
    """    private Dictionary<string, object?> CombatPlayState(Player player)
    {
        if (ReplayLite)
        {
            if (player.Creature != null && player.Creature.CurrentHp > 0)
                _lastKnownHp = player.Creature.CurrentHp;
            return new Dictionary<string, object?> { ["type"] = "decision", ["decision"] = "combat_play" };
        }
""",
)
open(p, "w").write(s)
print("fast_replay patch applied")
