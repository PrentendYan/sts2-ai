# 00 Game Overview (for readers new to the game)

Slay the Spire 2 (STS2, developed by Mega Crit) is a single-player deck-building roguelike. A run starts with a weak starter deck; the player fights monsters, collects cards and relics, and tries to clear three acts. Death ends the run, and saving/reloading is not allowed.

Game versions used: PPO and scorer work on v0.113.0 (later confirmed to play identically to v0.113.1); the open-source comparison and the Mac mod on v0.114.0.

The rules below were verified against code and experiment logs; items marked (inferred) are inferences.

## 1. Characters

Six playable characters, each with its own card pool and mechanics:

| Character | Name in code |
|---|---|
| Ironclad | Ironclad |
| Silent | Silent |
| Defect | Defect |
| Regent | Regent |
| Necrobinder | Necrobinder |
| The Fool | The Fool (Fool) |

Ironclad received the most training and has the best results; Silent is the hardest for our models.

## 2. Run structure: three acts, one map per act

- A run has three acts (Act 1-3). A win means defeating the Act 3 boss.
- Each act is an upward-branching map made of nodes ("floors"); at each step the player picks an adjacent node. Node types: normal combat, elite combat (harder, drops a relic), unknown room ("?", mostly events), shop, rest site, treasure chest; the boss sits at the top of each act.
- At the start of each act there is an "Ancient" choice: one of three strong rewards, which cannot be skipped.
- HP is restored once between acts (game rule; our early headless engine healed one extra time, a fidelity bug that was fixed).

## 3. Combat

- Turn-based. Each turn the player draws cards and has energy to play attacks, defense (block) and powers; enemies show their next-turn intent (e.g. how much damage).
- Potions are single-use items.
- HP carries over between fights within an act, so minimizing damage taken in each fight matters.
- In-combat decisions (which card, which target, when to use potions) were later delegated to the open-source combat solver CombatSolver.

## 4. Non-combat decisions (handled by our network / scorer)

The code groups non-combat decisions into seven kinds:

| Kind | Code name | Description |
|---|---|---|
| Card reward | card_reward | After combat, pick one of several cards to add to the deck, or skip |
| Shop | shop | Spend gold on cards / relics / potions, or the card-removal service (price increases each use; measured median 100 gold) |
| Relic | relic | Choose a relic (Ancient, chest, etc.) |
| Card removal | remove | Remove a card from the deck (shop service or after an event) |
| Event | event | Text event in a "?" room; pick an option (some trade HP for rewards) |
| Map | map | Choose the next node (elite vs. normal combat, whether to visit a shop / rest site) |
| Rest site | rest | Heal, or upgrade a card |

Deck building is the core of the game: deck strength decides whether the player survives the later bosses. Our diagnostics repeatedly showed that most losses happen at the Act 3 boss, with the deck not being strong enough by then as the root cause (inferred, see docs/02).

## 5. Difficulty: Ascension (A0-A10)

- A0 is the base difficulty; each level adds one penalty, cumulative up to A10.
- Two key rules:
  - A9: enemies deal more damage.
  - A10: Act 3 ends with two final bosses back to back, with no healing in between. The first boss takes on average about 52% of max HP, which is the main reason for the low win rate against the second boss (about 30%) (see docs/02).
- This project's acceptance difficulty is A10.

## 6. What "win rate" means

- Win rate = runs that reach and defeat the last boss / total runs. Each run uses a seed that determines its randomness; two methods are compared on the same seeds as pairs, with a sign test (McNemar).
- An A10 win requires defeating both final bosses. Our early engine declared a win after the first final boss; the A10 "2.4-3.3%" reported at that time is invalid.
- Four stage metrics are commonly reported:
  - B1 / Act 1 boss %: share of runs that beat the Act 1 boss
  - B2 / Act 2 boss %: beat the Act 2 boss
  - B3a / Act 3 first boss %: beat the first final boss of Act 3
  - WIN / win %: at A10, also beat the second final boss
- Reference: human players at A10 (five characters, 293,761 runs) score 61.2 / 32.4 / 22.7 / 16.9% on these four metrics.

## 7. Rule boundaries (self-imposed)

- No save-scumming: no save/load and no replaying a lost fight. Every run is played from start to finish.
- Network and scorer inputs use only information visible on the player's screen.
- Exception: from 11-19 the combat solver is allowed to be omniscient, standing in for "a human playing the fights"; this applies only to the combat solver (see docs/01).
