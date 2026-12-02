using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Sts2Headless;

class Program
{
    private static readonly JsonSerializerOptions JsonOpts = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
        WriteIndented = false,
    };

    /// <summary>
    /// Locate the directory containing sts2.dll: STS2_LIB env, walk up from BaseDirectory, then BaseDirectory/lib.
    /// </summary>
    private static string ResolveLibDirectory()
    {
        var envLib = Environment.GetEnvironmentVariable("STS2_LIB");
        if (!string.IsNullOrWhiteSpace(envLib))
        {
            var p = Path.GetFullPath(envLib.Trim());
            if (Directory.Exists(p) && File.Exists(Path.Combine(p, "sts2.dll")))
                return p;
        }

        var dir = AppContext.BaseDirectory;
        for (var depth = 0; depth < 16 && !string.IsNullOrEmpty(dir); depth++)
        {
            var candidate = Path.Combine(dir, "lib");
            if (Directory.Exists(candidate) && File.Exists(Path.Combine(candidate, "sts2.dll")))
                return Path.GetFullPath(candidate);
            dir = Directory.GetParent(dir)?.FullName ?? "";
        }

        return Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "lib"));
    }

    [ThreadStatic] private static bool _inFirstChanceLog;

    /// <summary>
    /// Diagnostics only, off unless STS2_FCE_LOG names a directory: append every first-chance
    /// exception (including ones the host or game swallows) with the throwing call stack, so
    /// silently lost gameplay effects can be found. No effect on game behaviour.
    /// </summary>
    private static void InstallFirstChanceLog()
    {
        var dir = Environment.GetEnvironmentVariable("STS2_FCE_LOG");
        if (string.IsNullOrWhiteSpace(dir)) return;
        Directory.CreateDirectory(dir);
        var writer = new StreamWriter(Path.Combine(dir, $"fce_{Environment.ProcessId}.log"), append: true) { AutoFlush = true };
        AppDomain.CurrentDomain.FirstChanceException += (_, e) =>
        {
            if (_inFirstChanceLog) return;
            _inFirstChanceLog = true;
            try
            {
                var frames = new System.Diagnostics.StackTrace(1, false).GetFrames()
                    .Select(f => f.GetMethod())
                    .Where(m => m?.DeclaringType?.FullName is string n && (n.StartsWith("MegaCrit.") || n.StartsWith("Sts2Headless.")))
                    .Take(6)
                    .Select(m => m!.DeclaringType!.FullName + "::" + m.Name);
                var msg = e.Exception.Message.Replace('\n', ' ').Replace('\t', ' ');
                if (msg.Length > 200) msg = msg[..200];
                lock (writer) writer.WriteLine($"{e.Exception.GetType().Name}\t{msg}\t{string.Join(" < ", frames)}\t{DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
            }
            catch { }
            finally { _inFirstChanceLog = false; }
        };
    }

    static void Main(string[] args)
    {
        // Prevent unhandled exceptions from crashing the process
        AppDomain.CurrentDomain.UnhandledException += (_, e) =>
        {
            Console.Error.WriteLine($"[FATAL] Unhandled: {e.ExceptionObject}");
        };
        TaskScheduler.UnobservedTaskException += (_, e) =>
        {
            Console.Error.WriteLine($"[WARN] Unobserved task exception: {e.Exception}");
            e.SetObserved();
        };

        InstallFirstChanceLog();

        var libDir = ResolveLibDirectory();

        AssemblyLoadContext.Default.Resolving += (ctx, name) =>
        {
            var path = Path.Combine(libDir, name.Name + ".dll");
            if (File.Exists(path))
                return ctx.LoadFromAssemblyPath(Path.GetFullPath(path));

            // Teacher: CombatSolver + RitsuLib live outside lib/ (never copied into it).
            foreach (var candidate in RunSimulator.TeacherAssemblyCandidates(name.Name))
            {
                if (File.Exists(candidate))
                    return ctx.LoadFromAssemblyPath(Path.GetFullPath(candidate));
            }

            // Also check game directory (via STS2_GAME_DIR env var)
            var gameDir = Environment.GetEnvironmentVariable("STS2_GAME_DIR") ?? "";
            if (!string.IsNullOrEmpty(gameDir))
            {
                path = Path.Combine(gameDir, name.Name + ".dll");
                if (File.Exists(path))
                    return ctx.LoadFromAssemblyPath(path);
            }

            return null;
        };

        var sim = new RunSimulator();
        RunSimulator.CommandThreadId = Environment.CurrentManagedThreadId;
        RunSimulator.NestedCardRewardPrompt = NestedCardRewardPrompt;
        RunSimulator.NestedCardSelectPrompt = NestedCardSelectPrompt;
        RunSimulator.NestedBundlePrompt = NestedBundlePrompt;
        sim.InstallCommandThreadPrompt();
        // sts2 is resolved at runtime: look the loaded assembly up by name (a typeof here would load it at JIT time).
        var gameAsm = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "sts2");
        WriteLine(new Dictionary<string, object?>
        {
            ["type"] = "ready",
            ["version"] = "0.2.0",
            ["game_assembly_version"] = gameAsm?.GetName().Version?.ToString(),
            ["game_informational_version"] = gameAsm == null ? null : System.Reflection.CustomAttributeExtensions
                .GetCustomAttribute<System.Reflection.AssemblyInformationalVersionAttribute>(gameAsm)?.InformationalVersion,
        });

        string? line;
        while ((line = Console.ReadLine()) != null)
        {
            line = line.Trim();
            if (string.IsNullOrEmpty(line)) continue;

            Dictionary<string, object?>? result;
            try
            {
                var cmd = JsonSerializer.Deserialize<JsonElement>(line);
                result = HandleCommand(sim, cmd);
            }
            catch (JsonException ex)
            {
                result = new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"Invalid JSON: {ex.Message}" };
            }
            catch (Exception ex)
            {
                result = new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"{ex.GetType().Name}: {ex.Message}", ["stack_trace"] = ex.ToString() };
            }

            if (result != null)
            {
                WriteLine(result);
                if (result.TryGetValue("type", out var resultTypeObj) &&
                    string.Equals(resultTypeObj as string, "quit_result", StringComparison.Ordinal))
                {
                    break;
                }
            }
        }
        if (RunSimulator.IsForkChild) RunSimulator.ChildExit();
    }

    /// <summary>
    /// A card reward was offered synchronously on the command thread in the middle of a command. Send it as that
    /// command's reply and read commands until it is answered; the reply to the answering command is written by
    /// the main loop when the interrupted command finishes (one reply per command, as always).
    /// </summary>
    static int NestedCardRewardPrompt(Dictionary<string, object?> prompt)
    {
        WriteLine(prompt);
        var n = prompt.TryGetValue("cards", out var c) && c is System.Collections.ICollection col ? col.Count : 0;
        string? line;
        while ((line = Console.ReadLine()) != null)
        {
            line = line.Trim();
            if (string.IsNullOrEmpty(line)) continue;
            try
            {
                var cmd = JsonSerializer.Deserialize<JsonElement>(line);
                var name = cmd.TryGetProperty("cmd", out var cn) ? cn.GetString() : null;
                var action = cmd.TryGetProperty("action", out var an) ? an.GetString() : null;
                if (name == "action" && action == "skip_card_reward")
                    return -1;
                if (name == "action" && action == "select_card_reward" && cmd.TryGetProperty("args", out var args)
                    && args.TryGetProperty("card_index", out var ci) && ci.TryGetInt32(out var idx))
                {
                    if (idx >= 0 && idx < n) return idx;
                    WriteLine(new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"Invalid card index {idx}, {n} cards available" });
                    continue;
                }
            }
            catch (JsonException ex)
            {
                WriteLine(new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"Invalid JSON: {ex.Message}" });
                continue;
            }
            WriteLine(new Dictionary<string, object?> { ["type"] = "error",
                ["message"] = "A card reward is pending: answer with select_card_reward or skip_card_reward" });
        }
        return -1;
    }

    /// <summary>As NestedCardRewardPrompt, for a card selection; returns the chosen indices, or null for skip_select.</summary>
    static int[]? NestedCardSelectPrompt(Dictionary<string, object?> prompt, int min, int max, int n)
    {
        WriteLine(prompt);
        string? line;
        while ((line = Console.ReadLine()) != null)
        {
            line = line.Trim();
            if (string.IsNullOrEmpty(line)) continue;
            try
            {
                var cmd = JsonSerializer.Deserialize<JsonElement>(line);
                var name = cmd.TryGetProperty("cmd", out var cn) ? cn.GetString() : null;
                var action = cmd.TryGetProperty("action", out var an) ? an.GetString() : null;
                if (name == "action" && action == "skip_select")
                    return null;
                if (name == "action" && action == "select_cards" && cmd.TryGetProperty("args", out var args)
                    && args.TryGetProperty("indices", out var ie))
                {
                    var idx = (ie.ValueKind == JsonValueKind.String ? ie.GetString() ?? "" : ie.ToString())
                        .Split(',').Select(x => int.TryParse(x.Trim(), out var v) ? v : -1).Where(v => v >= 0 && v < n)
                        .Distinct().ToArray();
                    if (idx.Length > 0) return idx;
                    WriteLine(new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"No valid card index in '{ie}', {n} cards available" });
                    continue;
                }
            }
            catch (JsonException ex)
            {
                WriteLine(new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"Invalid JSON: {ex.Message}" });
                continue;
            }
            WriteLine(new Dictionary<string, object?> { ["type"] = "error",
                ["message"] = "A card selection is pending: answer with select_cards or skip_select" });
        }
        return null;
    }

    /// <summary>As NestedCardRewardPrompt, for a bundle selection (select_bundle); returns the bundle index.</summary>
    static int NestedBundlePrompt(Dictionary<string, object?> prompt, int n)
    {
        WriteLine(prompt);
        string? line;
        while ((line = Console.ReadLine()) != null)
        {
            line = line.Trim();
            if (string.IsNullOrEmpty(line)) continue;
            try
            {
                var cmd = JsonSerializer.Deserialize<JsonElement>(line);
                if (cmd.TryGetProperty("cmd", out var cn) && cn.GetString() == "action"
                    && cmd.TryGetProperty("action", out var an) && an.GetString() == "select_bundle"
                    && cmd.TryGetProperty("args", out var args) && args.TryGetProperty("bundle_index", out var bi)
                    && bi.TryGetInt32(out var idx) && idx >= 0 && idx < n)
                    return idx;
            }
            catch (JsonException ex)
            {
                WriteLine(new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"Invalid JSON: {ex.Message}" });
                continue;
            }
            WriteLine(new Dictionary<string, object?> { ["type"] = "error",
                ["message"] = $"A bundle selection is pending: answer with select_bundle (bundle_index 0..{n - 1})" });
        }
        return 0;
    }

    static void StripDescriptions(object? o)
    {
        if (o is Dictionary<string, object?> d)
        {
            d.Remove("description");
            foreach (var v in d.Values) StripDescriptions(v);
        }
        else if (o is System.Collections.IEnumerable e && o is not string)
        {
            foreach (var v in e) StripDescriptions(v);
        }
    }

    static Dictionary<string, object?>? HandleCommand(RunSimulator sim, JsonElement cmd)
    {
        var cmdType = cmd.GetProperty("cmd").GetString() ?? "";
        switch (cmdType)
        {
            case "start_run":
                if (MemStat.On) { MemStat.Track(sim.DebugRunState, sim.DebugNetService); sim.CleanUp(); MemStat.Write(); }
                return sim.StartRun(
                    cmd.TryGetProperty("character", out var ch) ? ch.GetString() ?? "Ironclad" : "Ironclad",
                    cmd.TryGetProperty("ascension", out var asc) ? asc.GetInt32() : 0,
                    cmd.TryGetProperty("seed", out var s) ? s.GetString() : null,
                    cmd.TryGetProperty("lang", out var lang) ? lang.GetString() ?? "en" : "en"
                );

            case "action":
            {
                var action = cmd.GetProperty("action").GetString() ?? "";
                Dictionary<string, object?>? actionArgs = null;
                if (cmd.TryGetProperty("args", out var argsElem))
                {
                    actionArgs = new Dictionary<string, object?>();
                    foreach (var prop in argsElem.EnumerateObject())
                    {
                        actionArgs[prop.Name] = prop.Value.ValueKind switch
                        {
                            JsonValueKind.Number => prop.Value.GetInt32(),
                            JsonValueKind.String => prop.Value.GetString(),
                            JsonValueKind.True => true,
                            JsonValueKind.False => false,
                            _ => prop.Value.ToString(),
                        };
                    }
                }
                return sim.ExecuteAction(action, actionArgs);
            }

            case "load_save":
            {
                var savePath = cmd.TryGetProperty("path", out var sp) ? sp.GetString() : null;
                var saveJson = cmd.TryGetProperty("json", out var sj) ? sj.GetString() : null;
                if (saveJson == null && savePath != null)
                {
                    if (!File.Exists(savePath))
                        return new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"Save file not found: {savePath}" };
                    saveJson = File.ReadAllText(savePath);
                }
                if (saveJson == null)
                    return new Dictionary<string, object?> { ["type"] = "error", ["message"] = "Provide 'path' or 'json' for load_save" };
                var loadLang = cmd.TryGetProperty("lang", out var le) ? (le.GetString() ?? "en") : "en";
                return sim.LoadSave(saveJson, loadLang);
            }
            case "teacher_action":
                return sim.TeacherAction(
                    cmd.TryGetProperty("budget_ms", out var tb) && tb.ValueKind == JsonValueKind.Number ? tb.GetInt32() : 3000,
                    cmd.TryGetProperty("reset", out var tr) && tr.ValueKind == JsonValueKind.True);

            case "csd_teacher":
                return sim.CsdTeacher(
                    cmd.TryGetProperty("budget_ms", out var cb) && cb.ValueKind == JsonValueKind.Number ? cb.GetInt32() : 3000,
                    cmd.TryGetProperty("seed", out var cs) && cs.ValueKind == JsonValueKind.Number ? cs.GetInt64() : 1,
                    cmd.TryGetProperty("shuffle", out var csh) && csh.ValueKind == JsonValueKind.True,
                    cmd.TryGetProperty("reseed", out var crs) && crs.ValueKind == JsonValueKind.True);

            case "csd_plan":
                return sim.CsdPlan(
                    cmd.TryGetProperty("budget_ms", out var pb) && pb.ValueKind == JsonValueKind.Number ? pb.GetInt32() : 3000,
                    cmd.TryGetProperty("k", out var pk) && pk.ValueKind == JsonValueKind.Number ? pk.GetInt32() : 8,
                    cmd.TryGetProperty("seed", out var ps) && ps.ValueKind == JsonValueKind.Number ? ps.GetInt64() : 1,
                    !(cmd.TryGetProperty("revote", out var prv) && prv.ValueKind == JsonValueKind.False));

            case "fork":
                return sim.Fork(cmd.GetProperty("in").GetString()!, cmd.GetProperty("out").GetString()!,
                    cmd.TryGetProperty("reseed", out var rsd) && rsd.ValueKind == JsonValueKind.Number ? rsd.GetInt64() : null,
                    cmd.TryGetProperty("probe", out var prb) ? prb.GetInt32() : -1);
            case "reseed":
                return sim.Reseed(cmd.GetProperty("seed").GetInt64());
            case "debug_hidden":
                return sim.DebugHidden();
            case "exit":
                if (RunSimulator.IsForkChild) RunSimulator.ChildExit();
                return new Dictionary<string, object?> { ["type"] = "error", ["message"] = "exit: not a fork child" };
            case "get_map":
                return sim.GetFullMap();

            case "set_player":
            {
                var args = new Dictionary<string, JsonElement>();
                foreach (var prop in cmd.EnumerateObject())
                    if (prop.Name != "cmd") args[prop.Name] = prop.Value;
                return sim.SetPlayer(args);
            }

            case "enter_room":
            {
                var roomType = cmd.TryGetProperty("type", out var rt) ? rt.GetString() ?? "" : "";
                var encounter = cmd.TryGetProperty("encounter", out var enc) ? enc.GetString() : null;
                var eventId = cmd.TryGetProperty("event", out var ev) ? ev.GetString() : null;
                return sim.EnterRoom(roomType, encounter, eventId);
            }

            case "set_draw_order":
            {
                var cards = new List<string>();
                if (cmd.TryGetProperty("cards", out var cardsArr))
                    foreach (var c in cardsArr.EnumerateArray())
                        cards.Add(c.GetString() ?? "");
                return sim.SetDrawOrder(cards);
            }

            case "write_continue_save":
            {
                var outputPath = cmd.TryGetProperty("path", out var op) ? op.GetString() : null;
                return sim.SaveCheckpoint(outputPath);
            }

            case "quit":
            {
                var outputPath = cmd.TryGetProperty("path", out var op) ? op.GetString() : null;
                if (!string.IsNullOrEmpty(outputPath))
                {
                    var saveResult = sim.SaveCheckpoint(outputPath);
                    bool saveOk = saveResult.TryGetValue("success", out var sObj) && sObj is bool b && b;
                    if (!saveOk)
                    {
                        // Save failed — do NOT clean up so the caller can retry with a different path.
                        return new Dictionary<string, object?>
                        {
                            ["type"] = "save_error",
                            ["save"] = saveResult,
                        };
                    }
                    sim.CleanUp();
                    return new Dictionary<string, object?>
                    {
                        ["type"] = "quit_result",
                        ["success"] = true,
                        ["save"] = saveResult,
                    };
                }
                sim.CleanUp();
                return new Dictionary<string, object?>
                {
                    ["type"] = "quit_result",
                    ["success"] = true,
                    ["save"] = null,
                };
            }

            default:
                return new Dictionary<string, object?> { ["type"] = "error", ["message"] = $"Unknown command: {cmdType}" };
        }
    }

    static void WriteLine(Dictionary<string, object?> data)
    {
        if (RunSimulator.CompactState) StripDescriptions(data);
        Console.Out.WriteLine(JsonSerializer.Serialize(data, JsonOpts));
        Console.Out.Flush();
    }
}
