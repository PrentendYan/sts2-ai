# t7q scorer-arm diagnostics (t7diag, read-only analysis, 11-20)

Data: out/t7q/{P,Q2,Q2r} on training machines A / B, read in place (no copies, no files modified); one nice 19 single process per machine, about 16 s each; aggregation computed on the machines, only counts returned (diag_<machine>.json, about 0.7 MB). Scripts: t7diag.py (machine side) and t7report.py (merge and tables); machine-side copy at [remote path omitted]. 600 games, 0 errors.
Scope: decision records cover only the seven logged categories (forced single-choice steps, in-combat steps, and unlogged card_select are excluded). Scorer scores come from the decision record scorer field (one score per candidate), policy probabilities from probs; policy_pick is the policy's top choice.

## 6. Conclusions (ordered by strength of evidence; facts / inferences separated)

| # | Cause | Evidence (numbers) | Type |
|---|---|---|---|
| 1 | Abyssal Baths event infinite loop: scorer first picks Immerse, then picks Linger on every screen, never Exit Baths, until HP loss kills it | 75 of 76 non-combat deaths in the scorer arms happen here (Q2 38 / Q2r 37), all in Act 1. Baths entered 44 / 44 times, Linger 386 / 367 times, Exit 0 times, death after entry 86.4% / 84.1%; P entered 40 times, Abstain 40 times, 0 deaths. At the final step Linger scores higher than Exit by +0.006..+0.023 (38/38, 37/37 all higher); at the same step the policy's Exit probability has median 0.999, policy top choice is Exit in 33/38, 32/37. HP before death median 5 (1-13), always <= that Linger's Damage (median 13). Same-seed P arm: 31 / 30 games beat the Act 1 boss, 25 / 25 beat the Act 2 boss, 2 / 2 wins | Fact |
| 1' | Share of the total gap | Q2r vs P: Act 1 boss discordant c = 78 pairs, 30 of them Baths deaths; Act 2 boss c = 129 pairs, 25 of them; Q2r Act 2 boss net gap 30 pairs (129 - 99). Q2 Act 2 boss c = 173 pairs, 25 of them | Fact; "without Baths, Q2r's Act 1 / Act 2 boss rates would be close to P" is an inference (later performance of these games had they survived is unknown) |
| 1'' | Why the scorer does not know it will die | Both options have identical vars (MaxHp / Damage / Heal are event-level variables; Linger and Exit carry the same set), so the scorer can only distinguish them by option title; scores drop as HP drops, but Linger stays above Exit | Fact: identical vars, score ordering; inference: the scorer did not learn that "Linger is repeated HP loss", and training data likely has very few samples dying in the Baths loop (training set not checked, UNKNOWN) |
| 2 | Handing rest sites to the scorer (Q2 only) is harmful | Q2 heals 92.3% (at full HP 93.0%, P 29.9%); smiths 5.8% vs P 25-63%. Upgraded cards before Act 2 boss 2.0 (P 4.3, Q2r 3.8). Q2r vs Q2 same seeds (differ only in rest site category): Act 1 boss b/c 33/10 p = 0.0006, Act 2 boss 84/25 p < 0.0001, Act 3 first boss 58/23 p = 0.0001, win 16/9 p = 0.23 | Fact (the only single-category split-arm comparison in this test) |
| 3 | Map path: scorer prefers elites, takes fewer monster fights / shops / rest sites | Picks elite when available 45.8% / 43.9% (P 20.3%); shop when available 72.9% / 70.7% (P 96.5%); rest site when available 83.7% / 84.2% (P 97.5%). Monster fights per game 8.95 / 9.51 (P 12.26), elite fights 3.68 / 3.87 (P 3.65). Deck at Act 2 boss 24.9 / 24.3 cards (P 27.3), HP ratio entering Act 3 boss 0.80 / 0.89 (P 0.92). In discordant pairs Q2r_b1, Q2r Act 1 monster fights 3.1 vs P 5.3 | Fact; "fewer monster fights -> fewer cards -> weaker deck -> loss" is an inference (no per-category split arm) |
| 4 | Card reward: skips more, favors rarity | Skip rate 23.3% / 25.2% (P 15.2%), Act 2 25.6% / 28.7% (P 17.4%), Defect 36.5% / 37.5% (P 12.0%). Picked cards common 47% (P 60%), uncommon 38% (P 30%), rare 15% (P 10%). Total card reward screens 8866 / 9455 (P 11053, also affected by fewer monster fights) | Fact; degree of harm inferred |
| 5 | Shop: buys half as many potions, spends less, buys card removal instead | Potions bought 277 / 307 (P 606); gold spent per game 376 / 409 (P 426); card removal purchases 107 / 124 (P 0); potions entering boss 1.4-1.6 (P 1.7). Gold before Act 3 boss 180 / 183 (P 166, gold left unspent) | Fact; degree of harm inferred |
| 6 | Other events: options nearly fixed, HP-loss options chosen more often | HP-loss option share 36.5% / 35.9% (P 28.6%). Examples: Self-Help Book 100% Read the Back (P 62%), Brain Leech 100% Rip the Leech Off (P 80%), Room Full of Cheese Gorge 89% / 88% (P 46%), Sunken Statue dive 94% (P 51%), Slippery Bridge Overcome 95% / 85% (P 60%) | Fact; good or bad UNKNOWN |
| 7 | Scorer and policy disagree on a very large surface | Scorer pick = policy top choice only about 50% (Q2, all categories); when they disagree, the policy's probability for the scorer's pick is < 0.01 in 69% (card reward) / 85% (shop) / 96% (card removal) / 42% (map path) | Fact |

### Harmful / harmless / beneficial by category (all inferred except rest site; this test has no per-category split arms)
| Category | Judgment | Basis |
|---|---|---|
| Rest site | Harmful (split-arm evidence) | Item 2, Q2r vs Q2 Act 2 boss 84/25 |
| Event | Harmful (inferred, strong evidence) | Abyssal Baths alone causes 75 Act 1 deaths; effect of other events UNKNOWN |
| Map path | Possibly harmful (inferred) | More elites / fewer monster fights / fewer shops and rest sites; both deck and HP entering boss are worse |
| Card reward | Possibly harmful (inferred) | Skip rate +8-10 points, Act 2 deck 2-3 cards smaller; confounded with map path effect |
| Shop | Possibly mildly harmful (inferred) | Half as many potions, gold left unspent |
| Card removal | Too few samples to judge | 0.24-0.28 per game; about 10% agreement with policy |
| Relic | No clear evidence of harm (inferred) | Relic count close to P (before Act 2 boss 10.9 / 10.8 vs 11.1); at large score gaps 77-82% agreement with policy, highest of the seven categories |
| Beneficial | No evidence of benefit found for any category in this data | - |

### Data on "override the policy only when the score gap is large" (section 5)
- Score gaps (top - second after merging identical candidates) are small: Q2 all categories median 0.0056, P90 0.020; gap < 0.005 in 45.9% (Q2r 48.8%), < 0.001 in 13.2%. Scores themselves are on the order of 0.2-0.6.
- Larger gap means more agreement with the policy: Q2 all categories 40.4% agreement at < 0.001, 67.1% at 0.02-0.05, 64.2% at >= 0.05; i.e. about 1/3 of large-gap decisions still contradict the policy.
- Gap at the final Baths step 0.006-0.023: a 0.005 threshold would not block it; a 0.025 threshold blocks all of them, but only about 9.9% of Q2 decisions have gap >= 0.02 (2841 / 28781). How much benefit a threshold scheme retains here is UNKNOWN (needs an experiment; not proposed in this task).

### Ironclad (summary of section 4)
- Beat Act 1 boss 96 -> 73 / 76, Act 2 81 -> 49 / 58, win 15 -> 2 / 5. Of the 23 / 20 games lost in Act 1, 8 / 8 are Baths deaths.
- Under P, Ironclad relies most on more fights and more cards: P Ironclad monster fights per game 13.6 (scorer arms 8.7 / 9.2), shop spend 527 gold (379 / 407), skip rate 12.9% (25.3% / 27.7%), skill share of picked cards 26.9% (17.7% / 19.0%). Inference: Ironclad drops the most due to Baths + fewer monster fights + too few skill (defense) cards combined; Q2 Ironclad heals at rest sites 85% (at full HP 85%), lowering upgrades (before Act 2 boss 2.0 vs P 5.4).

### Known limitations
- Pre-boss state is taken from the visible state of the act's last non-boss-room decision (before that decision), so the last smith / purchase may be missing; HP entering boss comes from fights.hp_in (accurate).
- path has no Treasure type (type set: Boss / Elite / Event / Map / Monster / RestSite / Shop); how treasure rooms are recorded is UNKNOWN, so the node table does not report treasure.
- P arm has 0 card removal decisions (never chose card_removal in shops, no event_deck_shrink records).
- P arm's only non-combat death (t7q_0000232 Necrobinder, Act 3 floor 12) last record is a card reward (hp 1/72), cause of death UNKNOWN. Another Q2 case: Hungry for Mushrooms at hp 7 chose Fragrant Mushroom (HpLoss 15); policy top choice was Big Mushroom (p 0.92).

## 1. Non-combat deaths (end_kind = death_noncombat)

### 1a Last decision at death (arm / category / event / chosen option)

| Arm | Category | Source | Event | Chosen option | Games |
|---|---|---|---|---|---|
| Q2 | event | event | Abyssal Baths | Linger | 38 |
| Q2r | event | event | Abyssal Baths | Linger | 37 |
| P | card_reward | reward | None | Invoke | 1 |
| Q2 | event | event | Hungry for Mushrooms | Fragrant Mushroom | 1 |

### 1b Abyssal Baths death details (before death = HP before the last Linger pick)

- Q2: 38 games; act {1: 38}; floor {3: 14, 4: 1, 5: 3, 6: 2, 7: 2, 8: 3, 9: 1, 11: 1, 12: 3, 13: 2, 14: 4, 15: 2}; hero {'Necrobinder': 6, 'Defect': 10, 'Ironclad': 8, 'Silent': 3, 'Regent': 5, 'Fool': 6}
  - HP before last Linger: median 5.5, range 1-13; that Linger's Damage median 13.0; games with HP <= Damage 38/38
  - Scorer score Linger - Exit at the final step: median +0.0127, range +0.0060..+0.0231 (games with > 0: 38/38)
  - Policy probability of Exit at the same step: median 0.9997, min 0.0510; games where policy top choice is Exit 33/38
  - Distribution of consecutive Abyssal Baths decisions in the record tail (up to 6): {6: 38} (6 = entire tail is Baths; actual count may be higher)
  - Same-seed P arm: beat Act 2 boss {'True': 25, 'False': 13}; P outcomes {'death_combat/a3': 23, 'death_combat/a1': 7, 'death_combat/a2': 6, 'victory/a3': 2}
- Q2r: 37 games; act {1: 37}; floor {3: 14, 4: 1, 5: 3, 6: 2, 7: 2, 8: 3, 9: 1, 11: 2, 12: 2, 13: 2, 14: 4, 15: 1}; hero {'Necrobinder': 6, 'Defect': 10, 'Ironclad': 8, 'Silent': 3, 'Regent': 5, 'Fool': 5}
  - HP before last Linger: median 5, range 1-11; that Linger's Damage median 13; games with HP <= Damage 37/37
  - Scorer score Linger - Exit at the final step: median +0.0115, range +0.0060..+0.0231 (games with > 0: 37/37)
  - Policy probability of Exit at the same step: median 0.9991, min 0.0510; games where policy top choice is Exit 32/37
  - Distribution of consecutive Abyssal Baths decisions in the record tail (up to 6): {6: 37} (6 = entire tail is Baths; actual count may be higher)
  - Same-seed P arm: beat Act 2 boss {'True': 25, 'False': 12}; P outcomes {'death_combat/a3': 23, 'death_combat/a1': 7, 'death_combat/a2': 5, 'victory/a3': 2}

Example (Q2 t7q_0000004_Necrobinder_A10): 
- act 1 floor 9 event/event Abyssal Baths hp 51/76 pick 0 (policy top 1) candidates ['Linger {"MaxHp": 2, "Damage": 8, "Heal": 10}', 'Exit Baths {"MaxHp": 2, "Damage": 8, "Heal": 10}'] policy probs [0.0, 1.0] scores [0.23583, 0.22959]
- act 1 floor 9 event/event Abyssal Baths hp 45/78 pick 0 (policy top 1) candidates ['Linger {"MaxHp": 2, "Damage": 9, "Heal": 10}', 'Exit Baths {"MaxHp": 2, "Damage": 9, "Heal": 10}'] policy probs [0.0, 1.0] scores [0.22768, 0.22148]
- act 1 floor 9 event/event Abyssal Baths hp 38/80 pick 0 (policy top 1) candidates ['Linger {"MaxHp": 2, "Damage": 10, "Heal": 10}', 'Exit Baths {"MaxHp": 2, "Damage": 10, "Heal": 10}'] policy probs [0.0, 1.0] scores [0.2183, 0.21211]
- act 1 floor 9 event/event Abyssal Baths hp 30/82 pick 0 (policy top 1) candidates ['Linger {"MaxHp": 2, "Damage": 11, "Heal": 10}', 'Exit Baths {"MaxHp": 2, "Damage": 11, "Heal": 10}'] policy probs [0.0, 1.0] scores [0.20775, 0.20165]
- act 1 floor 9 event/event Abyssal Baths hp 21/84 pick 0 (policy top 1) candidates ['Linger {"MaxHp": 2, "Damage": 12, "Heal": 10}', 'Exit Baths {"MaxHp": 2, "Damage": 12, "Heal": 10}'] policy probs [0.0, 1.0] scores [0.19599, 0.18998]
- act 1 floor 9 event/event Abyssal Baths hp 11/86 pick 0 (policy top 1) candidates ['Linger {"MaxHp": 2, "Damage": 13, "Heal": 10}', 'Exit Baths {"MaxHp": 2, "Damage": 13, "Heal": 10}'] policy probs [0.00085, 0.99915] scores [0.18317, 0.17721]

Other: P t7q_0000232_Necrobinder_A10 Necrobinder A3 floor 12 room=Monster lc=Mecha Knight
  - act 3 floor 9 rest/rest_site None hp 59/72 pick 0 (policy top 0) candidates ['HealRestSiteOption', 'SmithRestSiteOption', 'LiftRestSiteOption'] policy probs [0.99947, 0.0005, 4e-05] scores []
  - act 3 floor 10 card_reward/reward None hp 46/72 pick 0 (policy top 0) candidates ['Grave Warden', 'No Escape', 'Pull Aggro', 'skip'] policy probs [0.48031, 2e-05, 0.14025, 0.37942] scores []
  - act 3 floor 11 card_reward/reward None hp 1/72 pick 2 (policy top 2) candidates ['Parse', 'Delay', 'Invoke', 'skip'] policy probs [0.03642, 0.25692, 0.60408, 0.10259] scores []
Other: Q2 t7q_0000137_Fool_A10 Fool A3 floor 13 room=Event lc=Mecha Knight
  - act 3 floor 11 event/event_card_select None hp 59/94 pick 23 (policy top 23) candidates ['cards', 'cards', 'cards', 'cards', 'cards', 'cards', 'cards', 'cards'] policy probs [2e-05, 6e-05, 0.0001, 0.00085, 2e-05, 0.0003, 0.0, 0.00046] scores [0.59017, 0.59017, 0.59017, 0.58872, 0.5888, 0.59146, 0.59306, 0.59146]
  - act 3 floor 12 card_reward/reward None hp 7/94 pick 1 (policy top 1) candidates ['RUMMAGE.title', 'WAH_CHO.title', 'BOW_SMACK.title', 'skip'] policy probs [0.01512, 0.93388, 0.00031, 0.05069] scores [0.54287, 0.54678, 0.54497, 0.54459]
  - act 3 floor 13 event/event Hungry for Mushrooms hp 7/94 pick 1 (policy top 0) candidates ['Big Mushroom {"MaxHp": 20, "Cards": 2}', 'Fragrant Mushroom {"HpLoss": 15, "Cards": 2}'] policy probs [0.9161, 0.0839] scores [0.54514, 0.54591]

### 1c Choices of the three arms in Abyssal Baths (all decisions, not only death games)

| Arm | Entries (screen_step 0) | Decisions | Linger | Exit Baths | Other options | Avg Linger per entry | Died in Baths | Death after entry % |
|---|---|---|---|---|---|---|---|---|
| P | 40 | 40 | 0 | 0 | {'Abstain': 40} | 0.00 | 0 | 0.0 |
| Q2 | 44 | 430 | 386 | 0 | {'Immerse': 38, 'Abstain': 6} | 8.77 | 38 | 86.4 |
| Q2r | 44 | 411 | 367 | 0 | {'Immerse': 37, 'Abstain': 7} | 8.34 | 37 | 84.1 |

## 0. Outcome distribution (all 600 games)

| Arm | Combat death A1 | Combat death A2 | Combat death A3 | Non-combat death A1 | Non-combat death A2 | Non-combat death A3 | Win |
|---|---|---|---|---|---|---|---|
| P | 79 | 158 | 322 | 0 | 0 | 1 | 40 |
| Q2 | 80 | 208 | 255 | 38 | 0 | 1 | 18 |
| Q2r | 58 | 172 | 308 | 37 | 0 | 0 | 25 |

## 2. State before each act's boss (means)

Source: visible state of the act's last non-boss-room decision (deck / relics / gold / potions / max HP, state before that decision; a rest site smith or the last purchase may be missing); HP entering boss from hp_in of the act's boss fight in the run record fights; node counts from room types of that act in the path of the game's last decision (unknown rooms recorded by actual result: Event / Monster / Treasure / Shop).

### 2a Only games that reached the act's boss

| Metric | A1 P | A1 Q2 | A1 Q2r | A2 P | A2 Q2 | A2 Q2r | A3 P | A3 Q2 | A3 Q2r |
|---|---|---|---|---|---|---|---|---|---|
| Games | 570 | 541 | 545 | 472 | 418 | 439 | 327 | 199 | 272 |
| Deck size | 19.8 | 18.6 | 18.4 | 27.3 | 24.9 | 24.3 | 34.8 | 35.3 | 35.0 |
| Attack | 10.8 | 9.6 | 9.5 | 15.1 | 13.4 | 13.0 | 19.0 | 18.9 | 18.6 |
| Skill | 7.2 | 6.9 | 6.9 | 9.6 | 8.5 | 8.4 | 11.7 | 11.3 | 11.4 |
| Power | 0.4 | 0.7 | 0.7 | 1.1 | 1.6 | 1.5 | 2.4 | 2.8 | 2.8 |
| Curse | 1.3 | 1.4 | 1.4 | 1.4 | 1.4 | 1.4 | 1.8 | 2.2 | 2.3 |
| Status | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Upgraded | 1.8 | 0.9 | 2.0 | 4.3 | 2.0 | 3.8 | 7.3 | 5.2 | 7.8 |
| Relics | 5.8 | 5.6 | 5.6 | 11.1 | 10.9 | 10.8 | 16.4 | 16.7 | 16.5 |
| Gold | 156.0 | 151.3 | 153.0 | 161.0 | 161.3 | 157.3 | 166.3 | 179.7 | 182.9 |
| HP entering boss | 69.8 | 73.0 | 70.8 | 74.6 | 69.7 | 71.3 | 84.2 | 69.8 | 76.7 |
| HP entering boss / max | 0.89 | 0.94 | 0.91 | 0.92 | 0.86 | 0.89 | 0.92 | 0.80 | 0.89 |
| Max HP | 77.8 | 77.4 | 77.1 | 81.2 | 80.8 | 80.0 | 91.0 | 86.3 | 85.4 |
| Potions | 1.7 | 1.6 | 1.6 | 1.7 | 1.4 | 1.5 | 1.8 | 1.6 | 1.6 |
| Elite fights (act) | 1.6 | 1.7 | 1.7 | 1.5 | 1.8 | 1.8 | 1.2 | 1.4 | 1.5 |
| Monster fights (act) | 5.5 | 4.7 | 4.7 | 4.7 | 3.8 | 3.8 | 4.6 | 3.4 | 3.5 |
| Elite nodes (act) | 1.6 | 1.7 | 1.7 | 1.5 | 1.8 | 1.8 | 1.2 | 1.4 | 1.5 |
| Rest sites (act) | 3.0 | 3.7 | 3.7 | 3.0 | 3.5 | 3.5 | 2.6 | 3.2 | 3.2 |
| Shops (act) | 1.2 | 1.2 | 1.2 | 1.2 | 1.1 | 1.1 | 1.1 | 1.0 | 1.0 |
| Events (act) | 3.5 | 3.5 | 3.5 | 3.4 | 3.6 | 3.6 | 3.3 | 3.7 | 3.5 |

### 2b All games entering the act (games not reaching the boss use their last state before death; reference only)

| Metric | A1 P | A1 Q2 | A1 Q2r | A2 P | A2 Q2 | A2 Q2r | A3 P | A3 Q2 | A3 Q2r |
|---|---|---|---|---|---|---|---|---|---|
| Games | 600 | 600 | 600 | 521 | 482 | 505 | 363 | 274 | 333 |
| Deck size | 19.7 | 18.3 | 18.1 | 27.0 | 24.6 | 24.1 | 34.7 | 34.7 | 34.8 |
| Attack | 10.7 | 9.4 | 9.3 | 15.0 | 13.1 | 12.9 | 18.9 | 18.5 | 18.4 |
| Skill | 7.2 | 6.8 | 6.8 | 9.5 | 8.5 | 8.3 | 11.6 | 11.3 | 11.3 |
| Power | 0.4 | 0.7 | 0.7 | 1.1 | 1.6 | 1.5 | 2.3 | 2.7 | 2.7 |
| Curse | 1.4 | 1.4 | 1.4 | 1.4 | 1.4 | 1.4 | 1.8 | 2.2 | 2.3 |
| Status | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Upgraded | 1.7 | 0.8 | 1.9 | 4.2 | 1.9 | 3.7 | 7.2 | 5.1 | 7.4 |
| Relics | 5.7 | 5.3 | 5.3 | 10.9 | 10.6 | 10.6 | 16.1 | 16.0 | 15.9 |
| Gold | 162.0 | 152.6 | 154.4 | 167.5 | 170.6 | 165.1 | 175.8 | 193.3 | 191.2 |
| HP entering boss | 69.8 | 73.0 | 70.8 | 74.6 | 69.7 | 71.3 | 84.2 | 69.8 | 76.7 |
| HP entering boss / max | 0.89 | 0.94 | 0.91 | 0.92 | 0.86 | 0.89 | 0.92 | 0.80 | 0.89 |
| Max HP | 77.6 | 78.5 | 78.2 | 80.8 | 79.9 | 79.3 | 90.5 | 85.1 | 83.8 |
| Potions | 1.7 | 1.5 | 1.5 | 1.7 | 1.3 | 1.4 | 1.7 | 1.4 | 1.5 |
| Elite fights (act) | 1.6 | 1.6 | 1.6 | 1.5 | 1.8 | 1.8 | 1.2 | 1.4 | 1.4 |
| Monster fights (act) | 5.5 | 4.5 | 4.5 | 4.7 | 3.7 | 3.7 | 4.5 | 3.2 | 3.3 |
| Elite nodes (act) | 1.6 | 1.6 | 1.6 | 1.4 | 1.7 | 1.6 | 1.1 | 1.2 | 1.3 |
| Rest sites (act) | 2.9 | 3.4 | 3.4 | 2.8 | 3.2 | 3.3 | 2.4 | 2.7 | 2.8 |
| Shops (act) | 1.1 | 1.1 | 1.1 | 1.1 | 1.0 | 1.0 | 1.0 | 0.9 | 0.9 |
| Events (act) | 3.5 | 3.5 | 3.5 | 3.3 | 3.5 | 3.5 | 3.2 | 3.5 | 3.4 |

### 2c Discordant pairs: P beat the act's boss but the scorer arm did not (same seed)

**Q2r_b2: P beat Act 2 boss but Q2r did not, 129 pairs**; Q2r outcomes: {'death_combat|a2': 77, 'death_combat|a1': 27, 'death_noncombat|a1': 25}

| Metric | A1 P | A1 Q2r | A2 P | A2 Q2r |
|---|---|---|---|---|
| Games reaching this act's boss | 129 | 97 | 129 | 46 |
| Deck size | 19.9 | 17.1 | 27.4 | 23.2 |
| Attack | 10.7 | 8.8 | 14.9 | 12.8 |
| Skill | 7.3 | 6.2 | 9.7 | 7.4 |
| Power | 0.4 | 0.7 | 1.3 | 1.5 |
| Curse | 1.4 | 1.4 | 1.5 | 1.4 |
| Status | 0.0 | 0.0 | 0.0 | 0.0 |
| Upgraded | 2.0 | 1.9 | 4.4 | 3.1 |
| Relics | 5.9 | 4.9 | 11.2 | 10.0 |
| Gold | 153.7 | 153.0 | 151.9 | 195.6 |
| HP entering boss | 71.4 | 69.6 | 76.8 | 65.2 |
| HP entering boss / max | 0.91 | 0.90 | 0.93 | 0.77 |
| Max HP | 78.1 | 80.8 | 82.1 | 81.1 |
| Potions | 1.7 | 1.4 | 1.7 | 1.1 |
| Elite fights (act) | 1.6 | 1.3 | 1.6 | 1.8 |
| Monster fights (act) | 5.5 | 4.1 | 4.6 | 3.6 |
| Elite nodes (act) | 1.6 | 1.3 | 1.6 | 1.4 |
| Rest sites (act) | 3.1 | 3.1 | 3.0 | 2.6 |
| Shops (act) | 1.1 | 1.0 | 1.2 | 1.0 |
| Events (act) | 3.5 | 3.4 | 3.5 | 3.5 |

**Q2r_b1: P beat Act 1 boss but Q2r did not, 78 pairs**; Q2r outcomes: {'death_combat|a1': 48, 'death_noncombat|a1': 30}

| Metric | A1 P | A1 Q2r |
|---|---|---|
| Games reaching this act's boss | 78 | 33 |
| Deck size | 20.2 | 15.7 |
| Attack | 11.1 | 7.7 |
| Skill | 7.3 | 6.1 |
| Power | 0.4 | 0.3 |
| Curse | 1.4 | 1.5 |
| Status | 0.0 | 0.0 |
| Upgraded | 1.6 | 1.2 |
| Relics | 5.8 | 4.0 |
| Gold | 157.9 | 156.5 |
| HP entering boss | 71.4 | 64.6 |
| HP entering boss / max | 0.91 | 0.83 |
| Max HP | 78.0 | 84.5 |
| Potions | 1.9 | 0.9 |
| Elite fights (act) | 1.7 | 1.1 |
| Monster fights (act) | 5.3 | 3.1 |
| Elite nodes (act) | 1.7 | 0.9 |
| Rest sites (act) | 3.0 | 2.1 |
| Shops (act) | 1.2 | 0.6 |
| Events (act) | 3.7 | 3.4 |

**Q2_b2: P beat Act 2 boss but Q2 did not, 173 pairs**; Q2 outcomes: {'death_combat|a2': 104, 'death_combat|a1': 44, 'death_noncombat|a1': 25}

| Metric | A1 P | A1 Q2 | A2 P | A2 Q2 |
|---|---|---|---|---|
| Games reaching this act's boss | 173 | 138 | 173 | 79 |
| Deck size | 19.9 | 17.5 | 27.3 | 23.6 |
| Attack | 10.8 | 9.0 | 15.0 | 13.0 |
| Skill | 7.3 | 6.4 | 9.6 | 7.8 |
| Power | 0.5 | 0.6 | 1.3 | 1.5 |
| Curse | 1.4 | 1.4 | 1.5 | 1.4 |
| Status | 0.0 | 0.0 | 0.0 | 0.0 |
| Upgraded | 2.0 | 0.9 | 4.7 | 1.8 |
| Relics | 6.0 | 5.0 | 11.4 | 10.1 |
| Gold | 158.6 | 146.5 | 150.0 | 187.3 |
| HP entering boss | 70.9 | 72.9 | 77.4 | 64.7 |
| HP entering boss / max | 0.90 | 0.93 | 0.94 | 0.78 |
| Max HP | 78.3 | 80.3 | 82.2 | 80.9 |
| Potions | 1.8 | 1.4 | 1.8 | 1.0 |
| Elite fights (act) | 1.7 | 1.4 | 1.6 | 1.7 |
| Monster fights (act) | 5.4 | 4.3 | 4.6 | 3.6 |
| Elite nodes (act) | 1.7 | 1.4 | 1.6 | 1.5 |
| Rest sites (act) | 3.1 | 3.2 | 3.1 | 3.0 |
| Shops (act) | 1.1 | 1.0 | 1.2 | 1.0 |
| Events (act) | 3.5 | 3.3 | 3.4 | 3.6 |

**Q2_b1: P beat Act 1 boss but Q2 did not, 99 pairs**; Q2 outcomes: {'death_combat|a1': 68, 'death_noncombat|a1': 31}

| Metric | A1 P | A1 Q2 |
|---|---|---|
| Games reaching this act's boss | 99 | 50 |
| Deck size | 19.9 | 16.2 |
| Attack | 10.8 | 8.1 |
| Skill | 7.2 | 6.2 |
| Power | 0.4 | 0.4 |
| Curse | 1.4 | 1.5 |
| Status | 0.0 | 0.0 |
| Upgraded | 1.8 | 0.6 |
| Relics | 5.8 | 4.4 |
| Gold | 161.2 | 154.0 |
| HP entering boss | 70.5 | 66.7 |
| HP entering boss / max | 0.90 | 0.87 |
| Max HP | 78.2 | 82.7 |
| Potions | 1.8 | 0.9 |
| Elite fights (act) | 1.7 | 1.2 |
| Monster fights (act) | 5.4 | 3.4 |
| Elite nodes (act) | 1.7 | 1.0 |
| Rest sites (act) | 2.9 | 2.4 |
| Shops (act) | 1.1 | 0.7 |
| Events (act) | 3.7 | 3.3 |

Note: in 2c, per-act means are over games 'entering the act' (games not reaching the boss use their state before death); reach counts are in the first row.

## 3. Decision behavior by category (all heroes)

### 3 Card reward skip rate (screens with a skip option, reward + event sources; skips / screens)

| Arm | Act 1 | Act 2 | Act 3 | Whole run |
|---|---|---|---|---|
| P | 14.6% (731/5010) | 17.4% (665/3829) | 13.0% (287/2214) | 15.2% (1683/11053) |
| Q2 | 21.0% (932/4428) | 25.6% (797/3117) | 25.8% (341/1321) | 23.3% (2070/8866) |
| Q2r | 22.3% (990/4447) | 28.7% (955/3331) | 26.4% (442/1677) | 25.2% (2387/9455) |

### 3 Type / rarity of picked cards (% of picked cards)

| Arm | Cards picked | Attack | Skill | Power | Common | Uncommon | Rare |
|---|---|---|---|---|---|---|---|
| P | 9387 | 61.9 | 29.1 | 9.0 | 59.8 | 30.4 | 9.8 |
| Q2 | 6813 | 62.2 | 27.1 | 10.7 | 47.1 | 38.1 | 14.8 |
| Q2r | 7087 | 61.6 | 27.4 | 11.0 | 46.9 | 38.0 | 15.1 |

### 3 Shop (totals over all games; per-game mean = total / games in group)

| Arm | Games | Shop decisions | Gold spent per game | Cards bought | Relics bought | Potions bought | Other purchases | Leave shop | Mean gold on leaving | Other details |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 600 | 3444 | 426 | 1358 | 704 | 606 | 0 | 776 | 77 |  |
| Q2 | 600 | 2741 | 376 | 1234 | 564 | 277 | 107 | 559 | 60 | card_removal 107 |
| Q2r | 600 | 2964 | 409 | 1258 | 629 | 307 | 124 | 646 | 61 | card_removal 124 |

### 3 Card removal (remove-category decisions, source) and removed cards

| Arm | Removals | Per game | Source | Removed cards (Basic / Curse / Status / other) |
|---|---|---|---|---|
| P | 0 | 0.00 | {} | {} |
| Q2 | 146 | 0.24 | {'shop': 107, 'event_deck_shrink': 39} | {'Basic': 65, 'other': 77, 'Curse': 4} |
| Q2r | 165 | 0.28 | {'shop': 124, 'event_deck_shrink': 41} | {'Basic': 74, 'other': 84, 'Curse': 7} |

### 3 Map path (map decisions with multiple candidates)

| Arm | Decisions | Pick Monster % | Pick Elite % | Pick RestSite % | Pick Shop % | Pick Unknown % | Pick Treasure % | Monster picked when available % | Elite picked when available % | RestSite picked when available % | Shop picked when available % | Unknown picked when available % | Treasure picked when available % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | 6837 | 32.0 | 5.9 | 19.2 | 10.0 | 29.0 | 3.9 | 43.8 | 20.3 | 97.5 | 96.5 | 74.5 | 100.0 |
| Q2 | 6640 | 30.2 | 12.4 | 20.1 | 6.9 | 26.2 | 4.2 | 42.5 | 45.8 | 83.7 | 72.9 | 63.5 | 100.0 |
| Q2r | 7017 | 29.6 | 12.0 | 20.2 | 6.8 | 27.2 | 4.2 | 41.6 | 43.9 | 84.2 | 70.7 | 67.0 | 100.0 |

### 3 Nodes visited per game (path, whole-run total, per-game mean)

| Arm | Monster fights | Elite nodes | Rest sites | Shops | Events | Treasure (type absent in path, UNKNOWN) | Elite fights (fights) |
|---|---|---|---|---|---|---|---|
| P | 12.26 | 3.51 | 6.77 | 2.75 | 8.29 | 0.00 | 3.65 |
| Q2 | 8.95 | 3.46 | 7.28 | 2.31 | 7.92 | 0.00 | 3.68 |
| Q2r | 9.51 | 3.68 | 7.75 | 2.47 | 8.40 | 0.00 | 3.87 |

### 3 Events: share of picks with HP loss (HpLoss or Damage > 0)

| Arm | Event decisions | HP-loss picks | % |
|---|---|---|---|
| P | 3773 | 1080 | 28.6 |
| Q2 | 3829 | 1398 | 36.5 |
| Q2r | 4050 | 1453 | 35.9 |

### 3 Rest site options (by HP band)

| Arm | HP band | Decisions | Heal % | Smith % | Other |
|---|---|---|---|---|---|
| P | full | 625 | 29.9 | 62.9 | {'KINDLE': 16, 'DIG': 11, 'RESTORE': 18} |
| P | 50to99 | 2836 | 72.6 | 25.0 | {'DIG': 21, 'KINDLE': 13, 'RESTORE': 34} |
| P | lt50 | 600 | 100.0 | 0.0 | - |
| Q2 | full | 741 | 93.0 | 5.8 | {'LIFT': 3, 'DIG': 5, 'KINDLE': 1} |
| Q2 | 50to99 | 2886 | 92.3 | 5.8 | {'LIFT': 21, 'KINDLE': 11, 'DIG': 23} |
| Q2 | lt50 | 740 | 88.0 | 9.5 | {'KINDLE': 2, 'DIG': 11, 'LIFT': 6} |
| Q2r | full | 707 | 34.9 | 62.8 | {'DIG': 11, 'KINDLE': 5} |
| Q2r | 50to99 | 3238 | 74.2 | 25.0 | {'DIG': 19, 'KINDLE': 5, 'RESTORE': 1} |
| Q2r | lt50 | 705 | 100.0 | 0.0 | - |

### 3 Skip rate by hero (whole run)

| Arm | Ironclad | Silent | Defect | Regent | Necrobinder | Fool |
|---|---|---|---|---|---|---|
| P | 12.9% | 17.5% | 12.0% | 15.7% | 15.0% | 19.4% |
| Q2 | 25.3% | 12.3% | 36.5% | 23.9% | 17.0% | 23.8% |
| Q2r | 27.7% | 13.7% | 37.5% | 26.3% | 19.3% | 25.4% |

### 3 Option distribution for the 10 most common events (Neow / Ancient relic events excluded; counts)

**Self-Help Book**

| Arm | Entries | Decisions | Read a Random Passage | Read the Back | Read the Entire Book |
|---|---|---|---|---|---|
| P | 189 | 189 | 2 (1.1%) | 117 (61.9%) | 70 (37.0%) |
| Q2 | 187 | 187 | 0 (0.0%) | 187 (100.0%) | 0 (0.0%) |
| Q2r | 191 | 191 | 0 (0.0%) | 191 (100.0%) | 0 (0.0%) |

**This or That?**

| Arm | Entries | Decisions | That |
|---|---|---|---|
| P | 181 | 181 | 181 (100.0%) |
| Q2 | 167 | 167 | 167 (100.0%) |
| Q2r | 183 | 183 | 183 (100.0%) |

**Brain Leech**

| Arm | Entries | Decisions | Rip the Leech Off | Share Knowledge |
|---|---|---|---|---|
| P | 123 | 123 | 99 (80.5%) | 24 (19.5%) |
| Q2 | 132 | 132 | 132 (100.0%) | 0 (0.0%) |
| Q2r | 136 | 136 | 136 (100.0%) | 0 (0.0%) |

**Slippery Bridge**

| Arm | Entries | Decisions | Hold On | Overcome |
|---|---|---|---|---|
| P | 133 | 221 | 88 (39.8%) | 133 (60.2%) |
| Q2 | 124 | 131 | 7 (5.3%) | 124 (94.7%) |
| Q2r | 129 | 152 | 23 (15.1%) | 129 (84.9%) |

**Room Full of Cheese**

| Arm | Entries | Decisions | Gorge | Search |
|---|---|---|---|---|
| P | 113 | 113 | 52 (46.0%) | 61 (54.0%) |
| Q2 | 123 | 123 | 110 (89.4%) | 13 (10.6%) |
| Q2r | 128 | 128 | 112 (87.5%) | 16 (12.5%) |

**Potion Courier**

| Arm | Entries | Decisions | Grab Potions | Ransack |
|---|---|---|---|---|
| P | 114 | 114 | 0 (0.0%) | 114 (100.0%) |
| Q2 | 103 | 103 | 1 (1.0%) | 102 (99.0%) |
| Q2r | 111 | 111 | 3 (2.7%) | 108 (97.3%) |

**The Future of Potions?**

| Arm | Entries | Decisions | Insert {Rarity} Potion |
|---|---|---|---|
| P | 100 | 100 | 100 (100.0%) |
| Q2 | 90 | 90 | 90 (100.0%) |
| Q2r | 109 | 109 | 109 (100.0%) |

**Symbiote**

| Arm | Entries | Decisions | Approach | Kill with Fire |
|---|---|---|---|---|
| P | 100 | 100 | 100 (100.0%) | 0 (0.0%) |
| Q2 | 90 | 90 | 27 (30.0%) | 63 (70.0%) |
| Q2r | 99 | 99 | 18 (18.2%) | 81 (81.8%) |

**The Sunken Statue**

| Arm | Entries | Decisions | Dive into the Water | Grab the Sword |
|---|---|---|---|---|
| P | 89 | 89 | 45 (50.6%) | 44 (49.4%) |
| Q2 | 95 | 95 | 89 (93.7%) | 6 (6.3%) |
| Q2r | 95 | 95 | 89 (93.7%) | 6 (6.3%) |

**The Legends Were True**

| Arm | Entries | Decisions | Nab the Map | Slowly Find an Exit |
|---|---|---|---|---|
| P | 87 | 87 | 5 (5.7%) | 82 (94.3%) |
| Q2 | 91 | 91 | 0 (0.0%) | 91 (100.0%) |
| Q2r | 92 | 92 | 0 (0.0%) | 92 (100.0%) |

## 4. Ironclad only

| Arm | Games | Beat Act 1 boss | Beat Act 2 boss | Beat Act 3 first boss | Win | Non-combat deaths |
|---|---|---|---|---|---|---|
| P | 100 | 96 | 81 | 48 | 15 | 0 |
| Q2 | 100 | 73 | 49 | 12 | 2 | 8 |
| Q2r | 100 | 76 | 58 | 26 | 5 | 8 |

Ironclad non-combat deaths (arm, act): {('Q2', 1): 8, ('Q2r', 1): 8}

Ironclad Q2r_b2: 31 pairs; Q2r outcomes {'death_combat|a1': 11, 'death_combat|a2': 13, 'death_noncombat|a1': 7}

Ironclad Q2_b2: 40 pairs; Q2 outcomes {'death_combat|a1': 13, 'death_combat|a2': 20, 'death_noncombat|a1': 7}

### 4a Ironclad state in games that reached the act's boss

| Metric | A1 P | A1 Q2 | A1 Q2r | A2 P | A2 Q2 | A2 Q2r | A3 P | A3 Q2 | A3 Q2r |
|---|---|---|---|---|---|---|---|---|---|
| Games | 97 | 86 | 86 | 91 | 69 | 69 | 77 | 39 | 51 |
| Deck size | 20.1 | 18.1 | 17.9 | 27.7 | 24.3 | 23.8 | 35.4 | 34.0 | 35.1 |
| Attack | 11.9 | 10.8 | 10.6 | 16.1 | 15.0 | 14.8 | 20.1 | 20.5 | 21.0 |
| Skill | 6.1 | 5.2 | 5.1 | 8.5 | 6.4 | 6.0 | 10.5 | 8.6 | 9.0 |
| Power | 0.6 | 0.7 | 0.7 | 1.7 | 1.6 | 1.5 | 2.9 | 2.6 | 2.8 |
| Curse | 1.4 | 1.4 | 1.4 | 1.4 | 1.4 | 1.5 | 1.9 | 2.3 | 2.3 |
| Status | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Upgraded | 2.1 | 0.9 | 2.6 | 5.4 | 2.0 | 5.1 | 8.4 | 5.5 | 9.2 |
| Relics | 6.1 | 5.8 | 5.8 | 11.2 | 10.9 | 10.8 | 16.2 | 17.0 | 16.1 |
| Gold | 154.0 | 158.5 | 153.9 | 162.8 | 175.8 | 157.0 | 157.2 | 180.9 | 169.5 |
| HP entering boss | 76.0 | 78.3 | 76.3 | 82.9 | 77.5 | 79.5 | 91.5 | 71.2 | 86.5 |
| HP entering boss / max | 0.90 | 0.92 | 0.91 | 0.95 | 0.89 | 0.93 | 0.94 | 0.78 | 0.94 |
| Max HP | 84.0 | 84.2 | 83.6 | 86.8 | 86.6 | 85.5 | 97.0 | 91.6 | 91.8 |
| Potions | 1.8 | 1.5 | 1.4 | 1.6 | 1.3 | 1.6 | 1.8 | 1.5 | 1.6 |
| Elite fights (act) | 1.8 | 1.8 | 1.8 | 1.5 | 1.8 | 1.6 | 1.2 | 1.5 | 1.5 |
| Monster fights (act) | 5.7 | 4.8 | 4.8 | 4.5 | 3.7 | 3.8 | 4.5 | 3.5 | 3.6 |
| Elite nodes (act) | 1.8 | 1.8 | 1.8 | 1.5 | 1.8 | 1.6 | 1.2 | 1.5 | 1.5 |
| Rest sites (act) | 2.9 | 3.7 | 3.7 | 3.1 | 3.5 | 3.5 | 2.6 | 3.3 | 3.3 |
| Shops (act) | 1.2 | 1.2 | 1.2 | 1.3 | 1.1 | 1.2 | 1.2 | 1.1 | 1.2 |
| Events (act) | 3.4 | 3.3 | 3.4 | 3.4 | 3.8 | 3.7 | 3.2 | 3.4 | 3.3 |

### 4 Card reward skip rate (screens with a skip option, reward + event sources; skips / screens)

| Arm | Act 1 | Act 2 | Act 3 | Whole run |
|---|---|---|---|---|
| P | 10.8% (94/874) | 15.4% (109/708) | 13.1% (66/502) | 12.9% (269/2084) |
| Q2 | 21.9% (159/725) | 24.7% (119/482) | 36.1% (92/255) | 25.3% (370/1462) |
| Q2r | 23.1% (167/722) | 30.2% (158/523) | 34.0% (104/306) | 27.7% (429/1551) |

### 4 Type / rarity of picked cards (% of picked cards)

| Arm | Cards picked | Attack | Skill | Power | Common | Uncommon | Rare |
|---|---|---|---|---|---|---|---|
| P | 1820 | 60.9 | 26.9 | 12.2 | 54.2 | 34.6 | 11.2 |
| Q2 | 1096 | 71.3 | 17.7 | 11.0 | 47.8 | 36.6 | 15.6 |
| Q2r | 1125 | 69.8 | 19.0 | 11.2 | 48.3 | 36.0 | 15.7 |

### 4 Shop (totals over all games; per-game mean = total / games in group)

| Arm | Games | Shop decisions | Gold spent per game | Cards bought | Relics bought | Potions bought | Other purchases | Leave shop | Mean gold on leaving | Other details |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 100 | 689 | 527 | 258 | 148 | 127 | 0 | 156 | 84 |  |
| Q2 | 100 | 463 | 379 | 141 | 110 | 81 | 16 | 115 | 60 | card_removal 16 |
| Q2r | 100 | 506 | 407 | 165 | 115 | 81 | 17 | 128 | 65 | card_removal 17 |

### 4 Card removal (remove-category decisions, source) and removed cards

| Arm | Removals | Per game | Source | Removed cards (Basic / Curse / Status / other) |
|---|---|---|---|---|
| P | 0 | 0.00 | {} | {} |
| Q2 | 23 | 0.23 | {'shop': 16, 'event_deck_shrink': 7} | {'Basic': 11, 'other': 12} |
| Q2r | 22 | 0.22 | {'shop': 17, 'event_deck_shrink': 5} | {'Basic': 11, 'other': 11} |

### 4 Map path (map decisions with multiple candidates)

| Arm | Decisions | Pick Monster % | Pick Elite % | Pick RestSite % | Pick Shop % | Pick Unknown % | Pick Treasure % | Monster picked when available % | Elite picked when available % | RestSite picked when available % | Shop picked when available % | Unknown picked when available % | Treasure picked when available % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | 1283 | 30.0 | 8.4 | 19.2 | 10.9 | 27.7 | 3.7 | 41.8 | 28.2 | 96.1 | 97.2 | 71.3 | 100.0 |
| Q2 | 1093 | 27.1 | 13.5 | 19.9 | 8.1 | 27.0 | 4.4 | 38.2 | 47.9 | 81.0 | 84.0 | 66.3 | 100.0 |
| Q2r | 1146 | 27.0 | 12.1 | 20.4 | 7.9 | 28.4 | 4.3 | 37.8 | 43.0 | 82.4 | 79.6 | 71.1 | 100.0 |

### 4 Nodes visited per game (path, whole-run total, per-game mean)

| Arm | Monster fights | Elite nodes | Rest sites | Shops | Events | Treasure (type absent in path, UNKNOWN) | Elite fights (fights) |
|---|---|---|---|---|---|---|---|
| P | 13.59 | 4.13 | 7.73 | 3.25 | 9.22 | 0.00 | 4.23 |
| Q2 | 8.66 | 3.48 | 7.11 | 2.34 | 7.71 | 0.00 | 3.68 |
| Q2r | 9.22 | 3.60 | 7.55 | 2.57 | 8.04 | 0.00 | 3.74 |

### 4 Events: share of picks with HP loss (HpLoss or Damage > 0)

| Arm | Event decisions | HP-loss picks | % |
|---|---|---|---|
| P | 705 | 192 | 27.2 |
| Q2 | 637 | 235 | 36.9 |
| Q2r | 662 | 249 | 37.6 |

### 4 Rest site options (by HP band)

| Arm | HP band | Decisions | Heal % | Smith % | Other |
|---|---|---|---|---|---|
| P | full | 178 | 18.0 | 73.6 | {'KINDLE': 9, 'DIG': 3, 'RESTORE': 3} |
| P | 50to99 | 526 | 56.7 | 37.3 | {'KINDLE': 12, 'DIG': 8, 'RESTORE': 12} |
| P | lt50 | 69 | 100.0 | 0.0 | - |
| Q2 | full | 178 | 84.8 | 12.4 | {'LIFT': 3, 'DIG': 1, 'KINDLE': 1} |
| Q2 | 50to99 | 460 | 85.0 | 10.9 | {'LIFT': 9, 'KINDLE': 8, 'DIG': 2} |
| Q2 | lt50 | 73 | 69.9 | 21.9 | {'KINDLE': 2, 'DIG': 4} |
| Q2r | full | 163 | 14.1 | 83.4 | {'KINDLE': 4} |
| Q2r | 50to99 | 539 | 60.5 | 38.6 | {'KINDLE': 4, 'DIG': 1} |
| Q2r | lt50 | 53 | 100.0 | 0.0 | - |

## 5. Scorer resolution (draft_by = scorer and candidates >= 2; identical candidates (same card etc.) merged first taking the max score; excluded if fewer than 2 remain after merging)

### 5 Q2 top - second score gap

| Category | Decisions | P10 | P25 | Median | P75 | P90 | Gap < 0.001 % | Gap < 0.005 % |
|---|---|---|---|---|---|---|---|---|
| card_reward | 8916 | 0.0007 | 0.0020 | 0.0055 | 0.0127 | 0.0262 | 12.8 | 46.8 |
| shop | 2737 | 0.0004 | 0.0013 | 0.0039 | 0.0098 | 0.0210 | 19.1 | 56.1 |
| relic | 1356 | 0.0015 | 0.0041 | 0.0095 | 0.0199 | 0.0368 | 6.6 | 30.3 |
| remove | 146 | 0.0006 | 0.0021 | 0.0049 | 0.0119 | 0.0227 | 15.1 | 50.7 |
| event | 4339 | 0.0006 | 0.0017 | 0.0044 | 0.0098 | 0.0162 | 15.7 | 53.6 |
| map | 6640 | 0.0009 | 0.0023 | 0.0055 | 0.0105 | 0.0180 | 10.6 | 46.3 |
| rest/rest_site | 4367 | 0.0007 | 0.0033 | 0.0079 | 0.0118 | 0.0158 | 12.7 | 32.6 |
| rest/rest_card_select | 280 | 0.0004 | 0.0009 | 0.0024 | 0.0055 | 0.0113 | 25.0 | 70.7 |
| ALL | 28781 | 0.0007 | 0.0021 | 0.0056 | 0.0115 | 0.0199 | 13.2 | 45.9 |

### 5 Q2 by gap band: agreement of scorer pick with policy top choice (decisions / agree %)

| Category | <0.001 | <0.002 | <0.005 | <0.01 | <0.02 | <0.05 | >=0.05 |
|---|---|---|---|---|---|---|---|
| card_reward | 1200 / 34.6 | 983 / 40.4 | 2011 / 44.3 | 1902 / 50.7 | 1530 / 56.3 | 1007 / 59.5 | 283 / 60.8 |
| shop | 540 / 15.0 | 362 / 24.6 | 638 / 26.5 | 532 / 35.5 | 375 / 42.7 | 222 / 48.6 | 68 / 64.7 |
| relic | 98 / 41.8 | 79 / 41.8 | 239 / 49.4 | 283 / 55.5 | 319 / 65.8 | 285 / 80.4 | 53 / 77.4 |
| remove | 22 / 9.1 | 12 / 25.0 | 41 / 12.2 | 29 / 6.9 | 23 / 8.7 | 19 / 10.5 | 0 / - |
| event | 704 / 44.6 | 533 / 49.3 | 1103 / 53.4 | 948 / 56.4 | 854 / 58.3 | 197 / 87.3 | 0 / - |
| map | 736 / 48.8 | 694 / 51.6 | 1666 / 64.6 | 1758 / 69.9 | 1273 / 76.3 | 506 / 78.1 | 7 / 100.0 |
| rest/rest_site | 575 / 64.3 | 248 / 62.5 | 617 / 65.5 | 1351 / 70.6 | 1388 / 62.2 | 188 / 65.4 | 0 / - |
| rest/rest_card_select | 75 / 20.0 | 53 / 26.4 | 70 / 22.9 | 46 / 28.3 | 30 / 50.0 | 6 / 50.0 | 0 / - |
| ALL | 3950 / 40.4 | 2964 / 44.3 | 6385 / 51.2 | 6849 / 59.0 | 5792 / 61.8 | 2430 / 67.1 | 411 / 64.2 |

### 5 Q2 when disagreeing with the policy: policy probability of the scorer's pick

| Category | Disagreeing decisions | p < 0.01 % | 0.01-0.1 % | 0.1-0.5 % | >= 0.5 % |
|---|---|---|---|---|---|
| card_reward | 4617 | 69.2 | 16.1 | 14.7 | 0.0 |
| shop | 1897 | 84.9 | 9.0 | 6.1 | 0.0 |
| relic | 527 | 68.5 | 14.0 | 17.5 | 0.0 |
| remove | 130 | 96.2 | 1.5 | 2.3 | 0.0 |
| event | 1968 | 78.1 | 13.4 | 8.5 | 0.0 |
| map | 2245 | 41.5 | 12.0 | 46.5 | 0.0 |
| rest/rest_site | 1498 | 67.2 | 18.4 | 14.4 | 0.0 |
| rest/rest_card_select | 204 | 77.5 | 17.6 | 4.9 | 0.0 |

### 5 Q2r top - second score gap

| Category | Decisions | P10 | P25 | Median | P75 | P90 | Gap < 0.001 % | Gap < 0.005 % |
|---|---|---|---|---|---|---|---|---|
| card_reward | 9507 | 0.0007 | 0.0020 | 0.0052 | 0.0121 | 0.0246 | 12.8 | 47.8 |
| shop | 2958 | 0.0004 | 0.0012 | 0.0036 | 0.0092 | 0.0197 | 20.6 | 58.1 |
| relic | 1438 | 0.0015 | 0.0039 | 0.0092 | 0.0188 | 0.0353 | 6.7 | 30.7 |
| remove | 165 | 0.0008 | 0.0022 | 0.0047 | 0.0087 | 0.0163 | 12.7 | 53.3 |
| event | 4549 | 0.0005 | 0.0015 | 0.0040 | 0.0090 | 0.0154 | 16.4 | 56.1 |
| map | 7017 | 0.0009 | 0.0024 | 0.0056 | 0.0106 | 0.0177 | 10.0 | 44.9 |
| ALL | 25634 | 0.0007 | 0.0020 | 0.0051 | 0.0111 | 0.0204 | 13.2 | 48.8 |

### 5 Q2r by gap band: agreement of scorer pick with policy top choice (decisions / agree %)

| Category | <0.001 | <0.002 | <0.005 | <0.01 | <0.02 | <0.05 | >=0.05 |
|---|---|---|---|---|---|---|---|
| card_reward | 1282 / 38.9 | 1082 / 39.2 | 2212 / 43.6 | 2061 / 50.9 | 1574 / 55.7 | 1010 / 58.8 | 286 / 59.4 |
| shop | 633 / 17.7 | 386 / 23.6 | 706 / 24.1 | 543 / 36.5 | 397 / 41.6 | 223 / 52.5 | 70 / 65.7 |
| relic | 101 / 44.6 | 93 / 38.7 | 253 / 48.2 | 317 / 55.5 | 335 / 66.3 | 282 / 81.6 | 57 / 73.7 |
| remove | 21 / 14.3 | 18 / 16.7 | 49 / 10.2 | 44 / 9.1 | 20 / 15.0 | 13 / 0.0 | 0 / - |
| event | 777 / 45.2 | 612 / 43.0 | 1181 / 53.3 | 994 / 56.2 | 802 / 61.3 | 183 / 88.0 | 0 / - |
| map | 743 / 47.0 | 738 / 48.8 | 1695 / 62.6 | 1915 / 72.1 | 1396 / 77.3 | 525 / 78.3 | 5 / 100.0 |
| ALL | 3557 / 38.2 | 2929 / 40.2 | 6096 / 48.4 | 5874 / 57.3 | 4524 / 62.7 | 2236 / 67.7 | 418 / 62.9 |

### 5 Q2r when disagreeing with the policy: policy probability of the scorer's pick

| Category | Disagreeing decisions | p < 0.01 % | 0.01-0.1 % | 0.1-0.5 % | >= 0.5 % |
|---|---|---|---|---|---|
| card_reward | 4931 | 69.6 | 16.2 | 14.2 | 0.0 |
| shop | 2059 | 84.9 | 8.8 | 6.3 | 0.0 |
| relic | 565 | 67.1 | 15.4 | 17.5 | 0.0 |
| remove | 147 | 93.9 | 3.4 | 2.7 | 0.0 |
| event | 2094 | 79.3 | 12.4 | 8.4 | 0.0 |
| map | 2372 | 39.8 | 11.3 | 48.9 | 0.0 |
