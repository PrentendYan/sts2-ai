using System.Collections;
using System.Reflection;
using System.Runtime.InteropServices;
using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Models;

namespace Sts2Headless;

/// <summary>
/// Training-side search tools (study build sts2-cli-srch only; never used by evaluation):
///   fork {in, out, reseed?}: OS-level fork of the whole engine at the current decision. The child
///     talks over two FIFOs (in: commands, out: replies) and starts by replying with the decision state;
///     the parent replies {"type":"forked","pid"}. With reseed, the child first samples the player's
///     information set: draw pile reshuffled and every RunRngSet stream reinitialised from the seed.
///   reseed {seed}: the same information-set resampling in place.
///   debug_hidden: hidden state (true draw order, rng counters) for the study's checks only.
///   exit: child only, _exit(0).
/// </summary>
public partial class RunSimulator
{
    [DllImport("libc", SetLastError = true)] private static extern int fork();
    [DllImport("libc")] private static extern void _exit(int code);
    [DllImport("libc")] private static extern int waitpid(int pid, out int status, int options);
    [DllImport("libc", SetLastError = true)] private static extern int open(string path, int flags);
    [DllImport("libc")] private static extern int dup2(int oldfd, int newfd);
    private static int _devnull = -1;

    /// <summary>Runtime-internal pipes / eventfds (PAL synch manager, signal pipe, ...) and the parent's
    /// stdin/stdout pipe copies: the child must not write into them, or the parent's runtime threads
    /// consume the child's messages (pointers into the child's memory) and crash.</summary>
    private static List<int> SharedFds()
    {
        var res = new List<int>();
        foreach (var f in Directory.GetFiles("/proc/self/fd"))
        {
            if (!int.TryParse(Path.GetFileName(f), out var n) || n == 2) continue;
            string? t = null;
            try { t = new FileInfo(f).LinkTarget; } catch { }
            if (t != null && (t.StartsWith("pipe:") || t.StartsWith("anon_inode:"))) res.Add(n);
        }
        return res;
    }

    public static bool IsForkChild;
    private static readonly BindingFlags AnyInst = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

    public static void ChildExit() => _exit(0);
    private static readonly string? MarkDir = Environment.GetEnvironmentVariable("STS2_SRCH_MARK");
    [DllImport("libc")] private static extern int getpid();
    internal static void Mark(string m)
    {
        if (MarkDir == null) return;
        try { File.AppendAllText(Path.Combine(MarkDir, "mark_" + getpid() + ".log"), DateTime.UtcNow.ToString("HH:mm:ss.fff") + " " + m + "\n"); } catch { }
    }

    private readonly List<string> _reaped = new();
    public Dictionary<string, object?> Fork(string inPath, string outPath, long? reseed, int probe = -1)
    {
        if (_runState == null) return Error("No run in progress");
        _syncCtx.Pump();
        int reaped = 0;
        int rp;
        while ((rp = waitpid(-1, out var wst, 1 /*WNOHANG*/)) > 0) { reaped++; _reaped.Add(rp + ":" + ((wst & 0x7f) == 0 ? "exit" + ((wst >> 8) & 0xff) : "sig" + (wst & 0x7f))); }
        Console.Out.Flush();
        if (_devnull < 0) _devnull = open("/dev/null", 2 /*O_RDWR*/);
        var shared = SharedFds();
        var t0 = System.Diagnostics.Stopwatch.GetTimestamp();
        int pid = fork();
        if (pid < 0) return Error("fork failed errno=" + Marshal.GetLastWin32Error());
        if (pid == 0)
        {
            foreach (var fd in shared) dup2(_devnull, fd);
            if (probe == 0) _exit(3);
            IsForkChild = true;
            if (probe == 1) _exit(4);
            Mark("child start");
            if (probe == 2) _exit(5);
            var fin = new FileStream(inPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 1, false);
            var fout = new FileStream(outPath, FileMode.Open, FileAccess.Write, FileShare.ReadWrite, 1, false);
            Mark("fifos open");
            if (probe == 3) _exit(6);
            Console.SetIn(new StreamReader(fin));
            Console.SetOut(new StreamWriter(fout) { AutoFlush = true });
            Dictionary<string, object?>? rs = null;
            if (reseed.HasValue) rs = Reseed(reseed.Value);
            Mark("before detect");
            var st = DetectDecisionPoint();
            Mark("after detect");
            st["forked_child"] = true;
            if (rs != null && rs.TryGetValue("type", out var ty) && (ty as string) == "error") st["reseed_error"] = rs["message"];
            return st;
        }
        double us = (System.Diagnostics.Stopwatch.GetTimestamp() - t0) * 1e6 / System.Diagnostics.Stopwatch.Frequency;
        return new Dictionary<string, object?> { ["type"] = "forked", ["pid"] = pid, ["fork_us"] = Math.Round(us), ["reaped"] = reaped, ["reaped_status"] = _reaped.TakeLast(5).ToList(), ["shared_fds"] = shared.Count };
    }

    private static IDictionary? RunRngs(object runState)
    {
        object? rngSet = ((MegaCrit.Sts2.Core.Runs.IRunState)runState).Rng;
        return rngSet?.GetType().GetField("_rngs", AnyInst)?.GetValue(rngSet) as IDictionary;
    }

    public Dictionary<string, object?> Reseed(long seed)
    {
        try
        {
            if (_runState == null) return Error("No run in progress");
            var rnd = new System.Random(unchecked((int)(seed ^ (seed >> 32))));
            var streams = new List<string>();
            var rngs = RunRngs(_runState);
            if (rngs == null) return Error("RunRngSet._rngs not found");
            foreach (DictionaryEntry e in rngs)
            {
                var rng = e.Value!;
                var mr = rng.GetType().GetField("_random", AnyInst)!.GetValue(rng)!;
                ulong s = (ulong)rnd.NextInt64() ^ ((ulong)rnd.NextInt64() << 1);
                mr.GetType().GetMethod("Reinitialise", AnyInst, new[] { typeof(ulong) })!.Invoke(mr, new object[] { s });
                streams.Add(e.Key!.ToString()!);
            }
            // the process-wide Chaotic stream (crypto-seeded per process; a few game effects read it)
            var chaotic = typeof(MegaCrit.Sts2.Core.Random.Rng).GetProperty("Chaotic", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)?.GetValue(null);
            if (chaotic != null)
            {
                var cmr = chaotic.GetType().GetField("_random", AnyInst)!.GetValue(chaotic)!;
                cmr.GetType().GetMethod("Reinitialise", AnyInst, new[] { typeof(ulong) })!.Invoke(cmr, new object[] { (ulong)rnd.NextInt64() });
                streams.Add("Chaotic");
            }
            int nDraw = 0;
            var pcs = _runState.Players[0].PlayerCombatState;
            if (pcs?.DrawPile != null)
            {
                var draw = GetBackingList<CardModel>(pcs.DrawPile, "_cards");
                if (draw != null)
                {
                    for (int i = draw.Count - 1; i > 0; i--)
                    {
                        int j = rnd.Next(i + 1);
                        (draw[i], draw[j]) = (draw[j], draw[i]);
                    }
                    nDraw = draw.Count;
                }
            }
            return new Dictionary<string, object?> { ["type"] = "ok", ["streams"] = streams, ["draw_shuffled"] = nDraw };
        }
        catch (Exception ex) { return ErrorWithTrace("Reseed failed", ex); }
    }

    private static string MoveName(object? mv)
    {
        if (mv == null) return "null";
        foreach (var n in new[] { "Id", "StateId", "Name" })
            if (mv.GetType().GetProperty(n, AnyInst)?.GetValue(mv) is { } v) return v.ToString()!;
        return mv.ToString()!;
    }

    public Dictionary<string, object?> DebugHidden()
    {
        if (_runState == null) return Error("No run in progress");
        var res = new Dictionary<string, object?> { ["type"] = "hidden" };
        var counters = new Dictionary<string, object?>();
        var rngs = RunRngs(_runState);
        if (rngs != null)
            foreach (DictionaryEntry e in rngs)
            {
                var rng = e.Value!;
                var mr = rng.GetType().GetField("_random", AnyInst)!.GetValue(rng)!;
                var s0 = mr.GetType().GetField("_s0", AnyInst)!.GetValue(mr);
                counters[e.Key!.ToString()!] = new object?[] { rng.GetType().GetField("_counter", AnyInst)!.GetValue(rng), s0?.ToString() };
            }
        res["rng"] = counters;
        var pcs = _runState.Players[0].PlayerCombatState;
        if (pcs?.DrawPile != null) res["draw_order"] = pcs.DrawPile.Cards.Select(c => c.Id.Entry).ToList();
        var cs = CombatManager.Instance.DebugOnlyGetState();
        if (cs != null)
            res["enemy_next"] = cs.Enemies.Where(e => e != null).Select(e => MoveName(e.Monster?.NextMove)).ToList();
        res["threads"] = Directory.Exists("/proc/self/task") ? Directory.GetDirectories("/proc/self/task").Length : -1;
        return res;
    }
}
