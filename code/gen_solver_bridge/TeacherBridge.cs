using System.Diagnostics;
using System.Reflection;
using HarmonyLib;
using MegaCrit.Sts2.Core.Combat;
using MegaCrit.Sts2.Core.Context;
using MegaCrit.Sts2.Core.Entities.Cards;
using MegaCrit.Sts2.Core.Entities.Creatures;
using MegaCrit.Sts2.Core.Entities.Players;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Nodes;
using CS = CombatSolver;

namespace Sts2Headless;

/// <summary>
/// Teacher bridge: asks the in-process CombatSolver for the next combat action and maps it onto
/// sts2-cli's own action format. Never executes anything. Mirrors the initialisation done by
/// CombatSolver's OfflineSearchHarness (ModRuntime) minus the Godot bypasses, which sts2-cli's
/// managed Godot stubs make unnecessary.
/// </summary>
public partial class RunSimulator
{
    // ── static, once per process ──
    private static bool _teacherInitDone;
    private static string? _teacherInitError;
    private static IDisposable? _teacherSession;
    private static readonly List<string> _teacherPatchLog = new();
    private static readonly FieldInfo? _mainThreadIdField = AccessTools.Field(typeof(NGame), "_mainThreadId");

    private static readonly string[] TeacherSearchPatchTypes =
    {
        "CombatSolver.CombatStateTrackerIsolationPatch",
        "CombatSolver.PowerDynamicVarMaterializationGuardPatch",
        "CombatSolver.ModelDbGetIdCachePatch",
        "CombatSolver.BaseLibCloneConcurrencyPatch",
        "CombatSolver.BaseLibDynamicVarCloneMetadataPatch",
        "CombatSolver.RitsuDynamicVarCloneMetadataPatch",
        "CombatSolver.SimulationCardPileLookupPatch",
        "CombatSolver.RitsuFreePlayVoidIsolationPatch",
        "CombatSolver.RitsuFreePlayBoolIsolationPatch",
        "CombatSolver.RitsuFreePlayResolveIsolationPatch",
        "CombatSolver.RitsuBaseLibTargetTypeLookupPatch",
        "CombatSolver.RitsuBaseLibTargetTypeResolutionPatch",
        "CombatSolver.RitsuBaseLibTargetTypeEvidencePatch",
        "CombatSolver.PowerAmountComparisonPatch",
    };

    // ── per-run route cache ──
    private CombatState? _tCombat;
    private CS.SolverResult? _tResult;
    private List<CS.PlanAction>? _tRoute;
    private int _tPtr;
    private int _tValidatedTurn = -1;
    private readonly Queue<CS.PlanCardChoice> _tChoices = new();

    private static string? TEnv(string name)
        => Environment.GetEnvironmentVariable(name) is { Length: > 0 } v ? v : null;

    /// <summary>Paths probed by Program's assembly resolver. Must not touch CombatSolver types.</summary>
    public static IEnumerable<string> TeacherAssemblyCandidates(string? simpleName)
    {
        if (string.IsNullOrEmpty(simpleName))
            yield break;
        string ritsu = TEnv("STS2_TEACHER_RITSULIB_ROOT") ?? "./deps/ritsulib";
        if (simpleName == "CombatSolver")
            yield return TEnv("STS2_TEACHER_COMBATSOLVER_DLL")
                ?? "./deps/cs/CombatSolver/.godot/mono/temp/bin/Release/CombatSolver.dll";
        yield return Path.Combine(ritsu, "compat", "0.113.0", simpleName + ".dll");
        yield return Path.Combine(ritsu, "shared", simpleName + ".dll");
        yield return Path.Combine(ritsu, simpleName + ".dll");
    }

    public Dictionary<string, object?> TeacherAction(int budgetMs, bool reset)
    {
        var watch = Stopwatch.StartNew();
        try
        {
            if (reset)
                TeacherClearCache();
            if (_runState == null)
                return TeacherError("no run in progress");
            var player = _runState.Players[0];

            // Settle the engine the same way DetectDecisionPoint does before reading state.
            _syncCtx.Pump();

            if (_cardSelector.HasPending && _cardSelector.PendingOptions != null)
                return TeacherCardSelect(player);

            if (_cardSelector.HasPendingReward || _pendingBundles != null)
                return TeacherError("not a combat_play decision (pending selection)");
            if (!CombatManager.Instance.IsInProgress || !IsPlayPhase() || player.Creature.IsDead)
                return TeacherError("not a combat_play decision");
            var state = CombatManager.Instance.DebugOnlyGetState();
            if (state == null || state.CurrentSide != CombatSide.Player)
                return TeacherError("not a combat_play decision (no player-side combat state)");

            _tChoices.Clear();
            if (!ReferenceEquals(state, _tCombat))
                TeacherClearCache();

            int turn = player.PlayerCombatState!.TurnNumber;
            bool fromCache = false;
            Dictionary<string, object?>? mapped = null;
            string? cacheMiss = null;

            if (_tRoute != null && _tResult != null)
            {
                if (turn != _tValidatedTurn)
                {
                    // New turn: the route is only valid if the live state equals the solver's
                    // predicted turn-start state exactly (same rule as the mod's continuation reuse).
                    var expected = _tResult.Continuations.FirstOrDefault(c => c.StartTurnNumber == turn);
                    if (expected == null)
                        cacheMiss = "no_continuation_for_turn";
                    else
                    {
                        var live = WithMainThread(() => CS.ContinuationStamp.CaptureLive(state));
                        if (!string.Equals(expected.ExpectedState.StateText, live.StateText, StringComparison.Ordinal))
                            cacheMiss = "continuation_state_mismatch: " + expected.ExpectedState.DescribeFirstDifference(live);
                        else
                        {
                            _tValidatedTurn = turn;
                            while (_tPtr < _tRoute.Count && _tRoute[_tPtr].Turn < turn)
                                _tPtr++;
                        }
                    }
                }
                if (cacheMiss == null)
                {
                    if (_tPtr >= _tRoute.Count)
                        cacheMiss = "route_exhausted";
                    else if (_tRoute[_tPtr].Turn != turn)
                        cacheMiss = $"route_turn_mismatch planned={_tRoute[_tPtr].Turn} live={turn}";
                    else
                    {
                        mapped = TeacherMap(state, player, _tRoute[_tPtr], out cacheMiss);
                        fromCache = mapped != null;
                    }
                }
            }

            bool searched = false;
            long searchMs = 0;
            if (mapped == null)
            {
                string? initError = TeacherEnsureInit();
                if (initError != null)
                    return TeacherError("init failed: " + initError);
                var searchWatch = Stopwatch.StartNew();
                var result = TeacherSearch(state, Math.Clamp(budgetMs, 100, 600_000));
                searchMs = searchWatch.ElapsedMilliseconds;
                searched = true;
                TeacherClearCache();
                _tCombat = state;
                _tResult = result;
                _tRoute = result.BestNode.Actions.ToList();
                _tValidatedTurn = turn;
                _tPtr = 0;
                while (_tPtr < _tRoute.Count && _tRoute[_tPtr].Turn < turn)
                    _tPtr++;
                if (_tPtr >= _tRoute.Count)
                    return TeacherError("solver returned an empty route", searchMs, searched, cacheMiss);
                if (_tRoute[_tPtr].Turn != turn)
                    return TeacherError($"solver route starts at turn {_tRoute[_tPtr].Turn}, live turn {turn}", searchMs, searched, cacheMiss);
                string? mapError;
                mapped = TeacherMap(state, player, _tRoute[_tPtr], out mapError);
                if (mapped == null)
                {
                    var bad = _tRoute[_tPtr];
                    TeacherClearCache();
                    return TeacherError("cannot map fresh solver action: " + mapError
                        + $" ({bad.Kind} {bad.CardId}{bad.PotionId})", searchMs, searched, cacheMiss);
                }
            }

            var served = _tRoute![_tPtr];
            _tPtr++;
            foreach (var choice in served.GetActionChoicesInExecutionOrder())
                _tChoices.Enqueue(choice);

            var response = new Dictionary<string, object?>
            {
                ["type"] = "teacher",
                ["action"] = mapped["action"],
                ["args"] = mapped.GetValueOrDefault("args"),
                ["search_ms"] = searchMs,
                ["searched"] = searched,
                ["from_cache"] = fromCache,
                ["projected_hp_lost"] = _tResult?.ProjectedBattleHpLost,
                ["only_death_routes"] = _tResult?.OnlyDeathRoutesFound,
                ["boundary"] = _tResult?.BoundaryReason.ToString(),
                ["plan_turn"] = served.Turn,
                ["plan_index"] = _tPtr - 1,
                ["plan_len"] = _tRoute.Count,
                ["planned_choices"] = _tChoices.Count,
                ["plan"] = served.Kind == CS.PlanActionKind.UsePotion ? served.PotionId : served.CardId,
                ["wall_ms"] = watch.ElapsedMilliseconds,
            };
            if (cacheMiss != null)
                response["cache_miss"] = cacheMiss;
            return response;
        }
        catch (Exception ex)
        {
            TeacherClearCache();
            Exception root = ex;
            while (root.InnerException != null) root = root.InnerException;
            var err = TeacherError($"{root.GetType().Name}: {root.Message}");
            err["wall_ms"] = watch.ElapsedMilliseconds;
            err["stack_trace"] = root.StackTrace?.Split('\n').Take(8).Select(s => s.Trim()).ToList();
            return err;
        }
    }

    private void TeacherClearCache()
    {
        _tCombat = null;
        _tResult = null;
        _tRoute = null;
        _tPtr = 0;
        _tValidatedTurn = -1;
        _tChoices.Clear();
    }

    private static Dictionary<string, object?> TeacherError(string message, long searchMs = 0,
        bool searched = false, string? cacheMiss = null)
    {
        var d = new Dictionary<string, object?>
        {
            ["type"] = "teacher",
            ["action"] = null,
            ["error"] = message,
            ["search_ms"] = searchMs,
            ["searched"] = searched,
            ["from_cache"] = false,
        };
        if (cacheMiss != null) d["cache_miss"] = cacheMiss;
        return d;
    }

    /// <summary>Map one planned action onto the current combat_play indices; null + reason when it does not fit.</summary>
    private static Dictionary<string, object?>? TeacherMap(CombatState state, Player player, CS.PlanAction action, out string? reason)
    {
        reason = null;
        var alive = state.Enemies.Where(e => e != null && e.IsAlive).ToList();
        Creature? target = action.TargetCombatId.HasValue ? state.GetCreature(action.TargetCombatId) : null;
        int? targetIndex = null;
        if (target != null)
        {
            int ti = alive.IndexOf(target);
            if (ti >= 0) targetIndex = ti;
            else if (target.Side == CombatSide.Enemy)
            {
                reason = "planned target not alive";
                return null;
            }
        }

        switch (action.Kind)
        {
            case CS.PlanActionKind.EndTurn:
                return new Dictionary<string, object?> { ["action"] = "end_turn" };

            case CS.PlanActionKind.PlayCard:
            {
                var hand = player.PlayerCombatState!.Hand.Cards.ToList();
                CardModel card;
                try { card = CS.SolverController.FindCardForDeployment(hand, action); }
                catch (InvalidOperationException) { reason = $"card {action.CardId} not in hand"; return null; }
                if (!card.CanPlayTargeting(target))
                {
                    reason = $"card {action.CardId} not playable on planned target";
                    return null;
                }
                var args = new Dictionary<string, object?> { ["card_index"] = hand.IndexOf(card) };
                if (card.TargetType == TargetType.AnyEnemy)
                {
                    if (targetIndex == null) { reason = "AnyEnemy card without enemy target"; return null; }
                    args["target_index"] = targetIndex;
                }
                return new Dictionary<string, object?> { ["action"] = "play_card", ["args"] = args };
            }

            case CS.PlanActionKind.UsePotion:
            {
                var potion = player.GetPotionAtSlotIndex(action.PotionSlot);
                if (potion == null || !string.Equals(potion.Id.Entry, action.PotionId, StringComparison.Ordinal))
                {
                    reason = $"potion {action.PotionId} not at slot {action.PotionSlot}";
                    return null;
                }
                int pi = (player.Potions?.ToList() ?? new()).IndexOf(potion);
                if (pi < 0) { reason = "potion not in host potion list"; return null; }
                var args = new Dictionary<string, object?> { ["potion_index"] = pi };
                if (potion.TargetType == TargetType.AnyEnemy)
                {
                    if (targetIndex == null) { reason = "AnyEnemy potion without enemy target"; return null; }
                    args["target_index"] = targetIndex;
                }
                return new Dictionary<string, object?> { ["action"] = "use_potion", ["args"] = args };
            }
        }
        reason = $"unsupported plan action kind {action.Kind}";
        return null;
    }

    /// <summary>An in-combat card_select prompt: answer it from the choices carried by the last served action.</summary>
    private Dictionary<string, object?> TeacherCardSelect(Player player)
    {
        if (!CombatManager.Instance.IsInProgress)
            return TeacherError("card_select outside combat");
        if (_tChoices.Count == 0)
            return TeacherError("no planned choice for this card_select");
        var plan = _tChoices.Dequeue();
        var options = _cardSelector.PendingOptions!;
        var picked = new List<int>();
        foreach (var token in plan.Cards)
        {
            int idx = options
                .Select((card, i) => (card, i))
                .Where(o => !picked.Contains(o.i) && CS.CardChoiceSupport.MatchesToken(o.card, token))
                .Skip(token.OptionOccurrence)
                .Select(o => o.i)
                .DefaultIfEmpty(-1)
                .First();
            if (idx < 0)
                idx = options
                    .Select((card, i) => (card, i))
                    .Where(o => !picked.Contains(o.i) && CS.CardChoiceSupport.MatchesToken(o.card, token))
                    .Select(o => o.i)
                    .DefaultIfEmpty(-1)
                    .First();
            if (idx < 0)
            {
                TeacherClearCache();
                return TeacherError($"planned choice {token.CardId}+{token.UpgradeLevel} not among options");
            }
            picked.Add(idx);
        }
        if (picked.Count < _cardSelector.PendingMinSelect || picked.Count > _cardSelector.PendingMaxSelect)
        {
            TeacherClearCache();
            return TeacherError($"planned choice count {picked.Count} outside [{_cardSelector.PendingMinSelect},{_cardSelector.PendingMaxSelect}]");
        }
        return new Dictionary<string, object?>
        {
            ["type"] = "teacher",
            ["action"] = "select_cards",
            ["args"] = new Dictionary<string, object?> { ["indices"] = string.Join(",", picked) },
            ["search_ms"] = 0L,
            ["searched"] = false,
            ["from_cache"] = true,
            ["choice_effect"] = plan.Effect.ToString(),
        };
    }

    private static T WithMainThread<T>(Func<T> body)
    {
        // CombatSolver asserts NGame.IsMainThread() for root capture. sts2-cli never registers a
        // main thread, so register it only for the duration of the call and restore afterwards.
        object? previous = _mainThreadIdField?.GetValue(null);
        _mainThreadIdField?.SetValue(null, Environment.CurrentManagedThreadId);
        try { return body(); }
        finally { if (previous != null) _mainThreadIdField?.SetValue(null, previous); }
    }

    // Neutralize.OnPlay carries the engine's own Harmony prefix (LocPatches.NeutralizePrefix, a NullRef guard).
    // CombatSolver's root-capture audit rejects any OnPlay patch it cannot attribute to a mod manifest
    // (PredictionModPatchAudit: "Unknown Harmony patch"), so every Silent fight was refused. The solver mirrors the
    // vanilla IL and never runs the patched body, so the prefix is lifted for the duration of one search
    // (capture + solve) and re-applied afterwards; the engine never plays a card while a search runs.
    private static readonly MethodInfo? _neutOnPlay = typeof(MegaCrit.Sts2.Core.Models.Cards.Neutralize)
        .GetMethod("OnPlay", BindingFlags.Instance | BindingFlags.NonPublic);
    private static readonly MethodInfo? _neutPrefix = typeof(LocPatches)
        .GetMethod(nameof(LocPatches.NeutralizePrefix), BindingFlags.Static | BindingFlags.Public);
    private static Harmony? _neutHarmony;

    private static bool TeacherLiftNeutralizePatch()
    {
        if (_neutOnPlay == null || _neutPrefix == null) return false;
        var info = Harmony.GetPatchInfo(_neutOnPlay);
        if (info == null || !info.Prefixes.Any(p => p.PatchMethod == _neutPrefix)) return false;
        _neutHarmony ??= new Harmony("sts2headless.teacher.neutralize");
        _neutHarmony.Unpatch(_neutOnPlay, _neutPrefix);
        return true;
    }

    private static CS.SolverResult TeacherSearch(CombatState state, int budgetMs)
    {
        bool lifted = TeacherLiftNeutralizePatch();
        try { return TeacherSearchCore(state, budgetMs); }
        finally
        {
            if (lifted)
                _neutHarmony!.Patch(_neutOnPlay, new HarmonyMethod(_neutPrefix));
        }
    }

    private static CS.SolverResult TeacherSearchCore(CombatState state, int budgetMs)
    {
        var (root, names, damage, policy) = WithMainThread(() =>
        {
            var r = CS.CombatRootSnapshot.Capture(state);
            var n = CS.SolverDisplayNames.Capture(state);
            var d = CS.BattleDamageTracker.Observe(state);
            var settings = CS.SolverSettings.Capture();
            var p = CS.SolverController.CaptureSearchPolicy(
                settings, state, includeTurnSetup: false,
                theftPolicy: CS.SolverController.ResolveTheftPolicy(state));
            return (r, n, d, p);
        });
        var totals = new CS.SearchRequestWorkTotals();
        policy = policy with
        {
            RequestWorkTotals = totals,
            BudgetOverrideMilliseconds = budgetMs,
            Profile = policy.Profile with { SoftTimeBudgetMilliseconds = budgetMs },
        };
        var solver = new CS.CombatBeamSolver(root, names, damage, policy, searchProfile: policy.Profile);
        // Same as the offline harness / in-game: the solve runs on a worker thread.
        var task = Task.Run(solver.Solve);
        if (!task.Wait(TimeSpan.FromMilliseconds(budgetMs * 4L + 60_000)))
            throw new TimeoutException($"CombatBeamSolver.Solve exceeded {budgetMs * 4L + 60_000} ms");
        return task.GetAwaiter().GetResult();
    }

    private static string? TeacherEnsureInit()
    {
        if (_teacherInitDone)
            return _teacherInitError;
        _teacherInitDone = true;
        try
        {
            CS.SolverController.DisplayServerNameProvider = static () => "headless";

            string logDir = TEnv("STS2_TEACHER_LOG_DIR") ?? "./runs/teacher_logs";
            Directory.CreateDirectory(logDir);
            var logger = (CS.CombatSolverLog)Activator.CreateInstance(
                typeof(CS.CombatSolverLog),
                BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic,
                null, new object[] { logDir }, null)!;
            var loggerProp = typeof(CS.Entry).GetProperty("Logger",
                BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)!;
            loggerProp.GetSetMethod(nonPublic: true)!.Invoke(null, new object[] { logger });
            // STS2_TEACHER_SOLVER_LOG != "1": dispose the logger's journal before anything is written, so every later
            // write is dropped (CombatDiagnosticJournal.WriteCore returns once disposed) and no log file is created.
            if (TEnv("STS2_TEACHER_SOLVER_LOG") != "1")
            {
                var journal = typeof(CS.CombatSolverLog).GetProperty("Journal",
                    BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)?.GetValue(logger) as IDisposable;
                journal?.Dispose();
                _teacherPatchLog.Add("solver_log: " + (journal != null ? "off" : "journal missing"));
            }

            CS.SolverSearchProfile profile = (TEnv("STS2_TEACHER_PROFILE") ?? "Medium") switch
            {
                "Low" => TeacherPreset(CS.SolverPerformancePreset.Low),
                "High" => TeacherPreset(CS.SolverPerformancePreset.High),
                "VeryHigh" => TeacherPreset(CS.SolverPerformancePreset.VeryHigh),
                _ => TeacherPreset(CS.SolverPerformancePreset.Medium),
            };
            int dop = int.TryParse(TEnv("STS2_TEACHER_DOP"), out var parsedDop) ? Math.Clamp(parsedDop, 1, 8) : 1;
            CS.SolverSettings.ApplyForTesting(new CS.SolverSettingsData
            {
                PerformanceMigrationVersion = CS.SolverSettings.CurrentPerformanceMigrationVersion,
                PerformancePreset = CS.SolverPerformancePreset.Custom,
                SearchMaxExpandedNodes = profile.MaxExpandedNodes,
                SearchBeamWidth = profile.BeamWidth,
                SearchTimeLimitSeconds = 600,
                SearchMaxDegreeOfParallelism = dop,
                SearchMaxCardBranchesPerNode = profile.MaxCardBranchesPerNode,
                SearchMaxPileChoiceBranchesPerAction = profile.MaxPileChoiceBranchesPerAction,
                SearchMaxHandChoiceBranchesPerAction = profile.MaxHandChoiceBranchesPerAction,
                EnableNoGcRegion = false,
                NoGcRegionBudgetGigabytes = 1d,
                UseBeamWidthPortfolio = false,
                UseNoveltyPortfolio = false,
                StopAtAcceptableBattleHpLoss = false,
                OnlineStatisticsEnabled = false,
                SearchCompletionNotificationsEnabled = false,
                UseEarlyTurnExploration = false,
                PotionPolicy = CS.SolverPotionPolicy.Smart,
                RelicStrategyEnabled = true,
                RelicCounterRules = Array.Empty<CS.RelicCounterRule>(),
            });
            _teacherSession = CS.UnattendedTestRunner.BeginOfflineSession(new CS.UnattendedTestRunner.OfflineSessionOptions
            {
                FixedSearchBudget = true,
                SearchBudgetOverrideMilliseconds = 3000,
                SearchMaxDegreeOfParallelism = dop,
            });

            TeacherFreezeModCardPiles();
            TeacherApplySearchPatches();
            CS.ModelDbGetIdCachePatch.MarkModelRegistryInitialized();
            Console.Error.WriteLine("[TEACHER] init ok: " + string.Join(" | ", _teacherPatchLog));
            return null;
        }
        catch (Exception ex)
        {
            Exception root = ex;
            while (root.InnerException != null) root = root.InnerException;
            _teacherInitError = $"{root.GetType().Name}: {root.Message}";
            Console.Error.WriteLine("[TEACHER] init failed: " + ex);
            return _teacherInitError;
        }
    }

    private static CS.SolverSearchProfile TeacherPreset(CS.SolverPerformancePreset preset)
        => CS.SolverSettings.ResolvePerformanceValues(new CS.SolverSettingsData { PerformancePreset = preset }).Profile;

    private static void TeacherFreezeModCardPiles()
    {
        const BindingFlags flags = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        try
        {
            Type? registry = Type.GetType("STS2RitsuLib.CardPiles.ModCardPileRegistry, STS2-RitsuLib");
            if (registry == null) { _teacherPatchLog.Add("card_piles: registry type missing"); return; }
            if (registry.GetProperty("IsFrozen", flags)?.GetValue(null) is true) { _teacherPatchLog.Add("card_piles: already frozen"); return; }
            var freeze = registry.GetMethod("FreezeRegistrations", flags, null, new[] { typeof(string) }, null);
            freeze?.Invoke(null, new object[] { "Sts2HeadlessTeacher" });
            _teacherPatchLog.Add("card_piles: frozen=" + (registry.GetProperty("IsFrozen", flags)?.GetValue(null) ?? "?"));
        }
        catch (Exception ex)
        {
            Exception root = ex;
            while (root.InnerException != null) root = root.InnerException;
            _teacherPatchLog.Add($"card_piles: failed {root.GetType().Name}: {root.Message}");
        }
    }

    private static void TeacherApplySearchPatches()
    {
        var harmony = new Harmony("sts2headless.teacher.combatsolver");
        foreach (string typeName in TeacherSearchPatchTypes)
        {
            Type? patchType = typeof(CS.Entry).Assembly.GetType(typeName);
            if (patchType == null) { _teacherPatchLog.Add($"{typeName}: missing"); continue; }
            try
            {
                if (AccessTools.Method(patchType, "GetTargets")?.Invoke(null, null) is not System.Collections.IEnumerable list)
                {
                    _teacherPatchLog.Add($"{typeName}: no targets");
                    continue;
                }
                HarmonyMethod? Wrap(string n)
                {
                    var m = patchType.GetMethod(n, BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
                    return m == null ? null : new HarmonyMethod(m);
                }
                var prefix = Wrap("Prefix");
                var postfix = Wrap("Postfix");
                var transpiler = Wrap("Transpiler");
                var finalizer = Wrap("Finalizer");
                int patched = 0;
                foreach (object target in list)
                {
                    var method = TeacherResolvePatchTarget(target);
                    if (method == null) continue;
                    harmony.Patch(method, prefix, postfix, transpiler, finalizer);
                    patched++;
                }
                _teacherPatchLog.Add($"{typeName.Replace("CombatSolver.", "")}: {patched}");
            }
            catch (Exception ex)
            {
                Exception root = ex;
                while (root.InnerException != null) root = root.InnerException;
                _teacherPatchLog.Add($"{typeName}: failed {root.GetType().Name}: {root.Message}");
            }
        }
    }

    private static MethodBase? TeacherResolvePatchTarget(object target)
    {
        Type type = target.GetType();
        Type targetType = (Type)type.GetProperty("TargetType")!.GetValue(target)!;
        string methodName = (string)type.GetProperty("MethodName")!.GetValue(target)!;
        Type[] parameterTypes = (Type[]?)type.GetProperty("ParameterTypes")?.GetValue(target) ?? Array.Empty<Type>();
        object? methodType = type.GetProperty("HarmonyMethodType")?.GetValue(target);
        if (methodType is MethodType.Getter)
            return AccessTools.PropertyGetter(targetType, methodName);
        if (methodType is MethodType.Setter)
            return AccessTools.PropertySetter(targetType, methodName);
        if (methodType is MethodType.Constructor)
            return AccessTools.Constructor(targetType, parameterTypes);
        return AccessTools.Method(targetType, methodName, parameterTypes.Length == 0 ? null : parameterTypes)
            ?? AccessTools.Method(targetType, methodName);
    }
}
