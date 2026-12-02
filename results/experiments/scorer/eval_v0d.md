## 4.1 win head on test rows (after-state of the chosen option)

| subset | rows | win% | mean pred% | AUC V(after) | AUC V(base) |
|---|---|---|---|---|---|
| all | 530593 | 35.4 | 35.6 | 0.792 | 0.789 |
| A10 | 284174 | 31.5 | 31.5 | 0.781 | 0.777 |
| IRONCLAD | 125326 | 35.8 | 35.9 | 0.800 | 0.797 |
| IRONCLAD A10 | 71428 | 30.9 | 31.6 | 0.786 | 0.782 |
| SILENT | 134537 | 37.5 | 37.0 | 0.796 | 0.793 |
| SILENT A10 | 76686 | 34.3 | 33.8 | 0.785 | 0.781 |
| DEFECT | 92780 | 32.0 | 33.6 | 0.796 | 0.794 |
| DEFECT A10 | 49102 | 26.4 | 27.9 | 0.781 | 0.778 |
| REGENT | 87821 | 34.4 | 34.2 | 0.775 | 0.772 |
| REGENT A10 | 46837 | 32.9 | 30.7 | 0.769 | 0.766 |
| NECROBINDER | 80173 | 35.3 | 35.5 | 0.788 | 0.785 |
| NECROBINDER A10 | 39901 | 31.6 | 32.5 | 0.774 | 0.770 |
| FOOL | 9956 | 43.9 | 45.8 | 0.750 | 0.747 |
| FOOL A10 | 220 | 43.2 | 39.0 | 0.529 | 0.533 |
| card_reward | 268467 | 34.6 | 34.7 | 0.792 | 0.790 |
| card_reward A10 | 144210 | 30.8 | 30.8 | 0.782 | 0.779 |
| shop | 38981 | 36.3 | 37.0 | 0.809 | 0.807 |
| shop A10 | 20286 | 32.0 | 32.4 | 0.798 | 0.795 |
| relic | 36399 | 32.0 | 33.1 | 0.755 | 0.752 |
| relic A10 | 19517 | 28.3 | 29.1 | 0.733 | 0.727 |
| relic_rand | 94056 | 39.3 | 39.0 | 0.798 | 0.796 |
| relic_rand A10 | 52308 | 35.1 | 34.4 | 0.785 | 0.783 |
| remove | 20045 | 41.6 | 44.3 | 0.809 | 0.809 |
| remove A10 | 9785 | 37.0 | 39.8 | 0.804 | 0.805 |
| event | 72645 | 33.0 | 32.8 | 0.780 | 0.779 |
| event A10 | 38068 | 29.0 | 28.9 | 0.768 | 0.766 |
| act 1 A10 | 150257 | 21.1 | 20.7 | 0.686 | 0.677 |
| act 2 A10 | 88925 | 35.3 | 35.2 | 0.777 | 0.774 |
| act 3 A10 | 44989 | 58.7 | 60.5 | 0.793 | 0.792 |

### calibration (test, all rows / A10 rows; 10 bins by predicted)

| bin | pred% all | actual% all | n all | pred% A10 | actual% A10 | n A10 |
|---|---|---|---|---|---|---|
| 0 | 5.8 | 6.1 | 53060 | 6.0 | 5.9 | 29324 |
| 1 | 11.7 | 12.0 | 53059 | 11.7 | 12.0 | 36533 |
| 2 | 16.3 | 16.6 | 53059 | 16.3 | 16.5 | 38713 |
| 3 | 20.6 | 21.0 | 53059 | 20.6 | 21.1 | 35687 |
| 4 | 25.3 | 25.8 | 53059 | 25.2 | 26.2 | 28193 |
| 5 | 30.9 | 31.7 | 53059 | 30.9 | 32.2 | 23319 |
| 6 | 38.5 | 39.4 | 53060 | 38.6 | 40.0 | 23237 |
| 7 | 50.6 | 50.4 | 53059 | 50.6 | 50.5 | 24847 |
| 8 | 68.3 | 65.2 | 53059 | 68.2 | 65.1 | 24175 |
| 9 | 88.3 | 85.8 | 53060 | 87.3 | 84.3 | 20146 |

## 4.2 agreement with human A10 winners (test split)

top-1 of each method counted as agreeing when it is (one of) the option(s) the human took; shop: candidates = shelf items + leave, agreeing = top-1 in the bought set (leave if nothing bought).

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|

## 4.2a FOOL separately (val + test; all FOOL runs are v0.113.0)

| subset | runs | won runs | rows | win% | mean pred% | AUC |
|---|---|---|---|---|---|---|
| FOOL all asc | 555 | 173 | 18927 | 43.6 | 45.2 | 0.757 |
| FOOL A8-A10 | 18 | 3 | 539 | 26.5 | 32.4 | 0.725 |
| FOOL A10 | 14 | 3 | 443 | 32.3 | 33.6 | 0.727 |

FOOL agreement with FOOL winners (val + test): all ascensions / A8-A10

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 3906 | 38.8 | 40.3 | 35.1 | 24.9 |
| all | shop | 660 | 22.0 | 23.3 | 21.7 | 14.3 |
| all | relic | 519 | 34.9 | 48.2 | 40.5 | 33.3 |
| all | remove | 455 | 22.2 | 49.7 | 60.2 | 7.4 |

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 68 | 52.9 | 47.1 | 45.6 | 24.9 |
| all | shop | 10 | 20.0 | 20.0 | 10.0 | 15.7 |
| all | relic | 9 | 33.3 | 44.4 | 55.6 | 33.3 |
| all | remove | 6 | 16.7 | 33.3 | 83.3 | 6.6 |

## 4.2b rows offering a changed card (changed_cards.json) vs not (test split, all ascensions)

| subset | runs | won runs | rows | win% | mean pred% | AUC |
|---|---|---|---|---|---|---|
| options include a changed card | 2931 | 879 | 6759 | 39.0 | 39.2 | 0.811 |
| no changed card among options | 18088 | 3888 | 523834 | 35.4 | 35.6 | 0.792 |

agreement with winners (test, all ascensions):

changed card offered:

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 1526 | 38.5 | 46.3 | 44.8 | 24.9 |
| all | shop | 493 | 15.6 | 22.1 | 33.1 | 13.3 |
| all | remove | 619 | 27.1 | 40.7 | 63.5 | 5.4 |

no changed card offered:

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 91230 | 44.0 | 48.4 | 46.7 | 24.9 |
| all | shop | 13652 | 20.2 | 24.4 | 36.4 | 14.0 |
| all | relic | 11644 | 38.8 | 49.7 | 50.8 | 33.3 |
| all | remove | 7728 | 35.1 | 64.9 | 73.7 | 6.7 |

| all | card_reward | 44473 | 48.7 | 52.6 | 51.5 | 24.9 |
| IRONCLAD | card_reward | 10949 | 49.1 | 52.1 | 50.4 | 24.9 |
| SILENT | card_reward | 13190 | 51.3 | 55.5 | 53.9 | 24.9 |
| DEFECT | card_reward | 6464 | 43.3 | 48.8 | 48.4 | 24.8 |
| REGENT | card_reward | 7547 | 45.3 | 49.5 | 49.1 | 24.9 |
| NECROBINDER | card_reward | 6276 | 51.9 | 54.8 | 54.5 | 24.9 |
| FOOL | card_reward | 47 | 53.2 | 48.9 | 44.7 | 24.9 |
| all | shop | 6486 | 22.1 | 25.7 | 41.7 | 14.2 |
| IRONCLAD | shop | 1572 | 23.5 | 25.4 | 42.9 | 14.4 |
| SILENT | shop | 1919 | 21.3 | 28.2 | 44.0 | 13.8 |
| DEFECT | shop | 933 | 21.0 | 20.9 | 38.5 | 14.4 |
| REGENT | shop | 1139 | 22.0 | 24.8 | 40.6 | 14.2 |
| NECROBINDER | shop | 915 | 22.6 | 27.0 | 39.8 | 14.3 |
| FOOL | shop | 8 | 12.5 | 12.5 | 12.5 | 14.3 |
| all | relic | 5520 | 40.5 | 49.1 | 54.3 | 33.3 |
| IRONCLAD | relic | 1362 | 40.9 | 51.5 | 55.6 | 33.3 |
| SILENT | relic | 1608 | 40.5 | 50.5 | 54.3 | 33.3 |
| DEFECT | relic | 801 | 38.3 | 44.6 | 52.9 | 33.3 |
| REGENT | relic | 957 | 41.8 | 47.5 | 51.5 | 33.3 |
| NECROBINDER | relic | 786 | 40.2 | 48.7 | 56.7 | 33.3 |
| FOOL | relic | 6 | 33.3 | 50.0 | 66.7 | 33.3 |
| all | remove | 3622 | 36.5 | 67.4 | 77.9 | 6.2 |
| IRONCLAD | remove | 851 | 32.1 | 49.0 | 71.7 | 6.3 |
| SILENT | remove | 1088 | 30.4 | 71.5 | 83.5 | 6.2 |
| DEFECT | remove | 506 | 45.8 | 74.7 | 78.1 | 6.0 |
| REGENT | remove | 637 | 42.9 | 71.9 | 76.5 | 6.2 |
| NECROBINDER | remove | 536 | 39.9 | 76.5 | 78.2 | 6.5 |
| FOOL | remove | 4 | 0.0 | 25.0 | 100.0 | 6.0 |

## 4.3 confounding check: card rewards at A10 (val + test), per card

raw = win% when picked - win% when offered and not picked; strat = same gap inside deciles of the model's V(s) (state strength), weighted by offers; model = mean V(s+card) - V(s) over offers. Cards with >= 300 held-out A10 offers.

| char | cards | spearman(raw, strat) | spearman(raw, model) | spearman(strat, model) | mean raw | mean strat | mean model | share sign(raw)==sign(strat) |
|---|---|---|---|---|---|---|---|---|
| IRONCLAD | 100 | 0.72 | 0.72 | 0.54 | -0.060 | -0.014 | -0.005 | 0.81 |
| SILENT | 100 | 0.80 | 0.77 | 0.61 | -0.065 | -0.015 | -0.010 | 0.78 |
| DEFECT | 99 | 0.75 | 0.57 | 0.48 | -0.035 | -0.006 | +0.000 | 0.74 |
| REGENT | 99 | 0.82 | 0.66 | 0.58 | -0.046 | +0.001 | -0.003 | 0.72 |
| NECROBINDER | 95 | 0.81 | 0.71 | 0.58 | -0.059 | -0.015 | -0.005 | 0.83 |

IRONCLAD A10: top 8 / bottom 5 cards by raw gap (offers, pick%, raw, strat, model; win-rate points)

| card | offers | human pick% | raw | strat | model |
|---|---|---|---|---|---|
| Dark Embrace | 858 | 37.3 | +0.145 | +0.052 | +0.033 |
| Barricade | 840 | 28.0 | +0.137 | +0.084 | +0.017 |
| Feel No Pain | 1877 | 38.1 | +0.135 | +0.040 | +0.036 |
| Offering | 811 | 71.9 | +0.134 | +0.088 | +0.062 |
| Stoke | 842 | 49.5 | +0.100 | +0.092 | +0.063 |
| Burning Pact | 1792 | 44.3 | +0.093 | +0.051 | +0.030 |
| Pommel Strike+ | 606 | 61.9 | +0.080 | +0.058 | +0.033 |
| Impervious | 751 | 39.1 | +0.079 | +0.017 | +0.025 |
| Iron Wave | 5120 | 5.5 | -0.167 | -0.064 | -0.042 |
| Setup Strike+ | 592 | 12.5 | -0.183 | -0.143 | -0.017 |
| Cinder+ | 597 | 6.2 | -0.209 | +0.070 | -0.076 |
| Iron Wave+ | 553 | 7.1 | -0.228 | -0.109 | -0.042 |
| Breakthrough+ | 571 | 16.5 | -0.256 | -0.058 | -0.011 |

SILENT A10: top 8 / bottom 5 cards by raw gap (offers, pick%, raw, strat, model; win-rate points)

| card | offers | human pick% | raw | strat | model |
|---|---|---|---|---|---|
| Afterimage | 923 | 76.3 | +0.142 | +0.077 | +0.104 |
| Well-Laid Plans | 947 | 52.5 | +0.114 | +0.094 | +0.055 |
| Backflip+ | 713 | 62.3 | +0.102 | +0.061 | +0.019 |
| Deflect+ | 675 | 43.6 | +0.100 | +0.055 | +0.023 |
| Tools of the Trade | 871 | 53.2 | +0.092 | +0.077 | +0.048 |
| Footwork | 2082 | 78.0 | +0.079 | +0.116 | +0.038 |
| Prepared+ | 702 | 67.5 | +0.068 | +0.050 | +0.053 |
| Adrenaline | 899 | 73.2 | +0.065 | +0.049 | +0.056 |
| Memento Mori | 1991 | 4.1 | -0.193 | -0.137 | -0.055 |
| Strangle | 1920 | 12.7 | -0.201 | -0.136 | -0.038 |
| Master Planner | 909 | 15.3 | -0.212 | -0.146 | -0.055 |
| Dagger Spray+ | 686 | 12.4 | -0.236 | -0.016 | -0.041 |
| Flick-Flack+ | 704 | 9.5 | -0.336 | -0.090 | -0.042 |

DEFECT A10: top 8 / bottom 5 cards by raw gap (offers, pick%, raw, strat, model; win-rate points)

| card | offers | human pick% | raw | strat | model |
|---|---|---|---|---|---|
| Overclock | 1288 | 52.3 | +0.102 | +0.057 | +0.036 |
| Hotfix+ | 428 | 25.9 | +0.086 | +0.074 | -0.027 |
| Buffer | 592 | 40.2 | +0.084 | +0.085 | +0.038 |
| Iteration | 1297 | 25.1 | +0.080 | -0.003 | +0.020 |
| Machine Learning | 614 | 56.0 | +0.073 | +0.020 | +0.045 |
| Supercritical | 583 | 39.5 | +0.072 | +0.042 | +0.035 |
| Beam Cell+ | 412 | 27.2 | +0.072 | +0.080 | +0.000 |
| Multi-Cast | 554 | 10.5 | +0.067 | +0.084 | -0.037 |
| Consuming Shadow | 566 | 12.0 | -0.174 | -0.126 | -0.039 |
| Chaos | 1235 | 9.8 | -0.176 | -0.116 | -0.066 |
| Focused Strike | 3781 | 8.0 | -0.177 | -0.115 | -0.048 |
| Momentum Strike+ | 371 | 12.4 | -0.263 | -0.283 | -0.004 |
| Ball Lightning+ | 410 | 11.2 | -0.273 | -0.060 | -0.047 |

## 4.4 random relics (elite / treasure rooms; val + test)

obs = win% of runs given R - win% of the stratum (char x act x source); model = mean over those rows of [V(s+R) - V(s)] minus the stratum mean of the same quantity. Relics with >= 150 held-out rows.

relics: 106; sign agreement all 0.80; sign agreement where |obs| > 2 SE (45 relics) 0.98; spearman(obs, model) 0.78

| relic | rows | obs gap | SE | model gap | same sign |
|---|---|---|---|---|---|
| relic Sword of Jade | 845 | +0.134 | 0.017 | +0.0648 | y |
| relic Lizard Tail | 865 | +0.105 | 0.016 | +0.0475 | y |
| relic Mummified Hand | 884 | +0.100 | 0.016 | +0.0789 | y |
| relic Data Disk | 376 | +0.071 | 0.023 | +0.0564 | y |
| relic Sturdy Clamp | 857 | +0.067 | 0.016 | +0.0467 | y |
| relic Cloak Clasp | 946 | +0.063 | 0.015 | +0.0444 | y |
| relic Pocketwatch | 913 | +0.060 | 0.015 | +0.0711 | y |
| relic Bellows | 967 | +0.060 | 0.015 | +0.0365 | y |
| relic Horn Cleat | 1926 | +0.057 | 0.011 | +0.0312 | y |
| relic Rainbow Ring | 948 | +0.053 | 0.015 | +0.0379 | y |
| relic Tingsha | 294 | +0.052 | 0.027 | -0.0031 | n |
| relic Meat on the Bone | 960 | +0.049 | 0.015 | +0.0085 | y |
| relic Gambling Chip | 921 | +0.047 | 0.015 | +0.0273 | y |
| relic Toxic Egg | 620 | +0.044 | 0.019 | +0.0170 | y |
| relic Pantograph | 2022 | +0.043 | 0.010 | +0.0363 | y |
| relic Mango | 906 | +0.042 | 0.015 | +0.0099 | y |
| relic Captain's Wheel | 951 | +0.042 | 0.015 | +0.0093 | y |
| relic Gold-Plated Cables | 205 | +0.042 | 0.032 | +0.0066 | y |
| relic Self-Forming Clay | 309 | +0.041 | 0.027 | +0.0324 | y |
| relic Chandelier | 871 | +0.039 | 0.016 | +0.0125 | y |
| relic Regalite | 174 | +0.036 | 0.035 | +0.0227 | y |
| relic Razor Tooth | 905 | +0.031 | 0.015 | +0.0153 | y |
| relic Gorget | 3824 | +0.031 | 0.007 | +0.0300 | y |
| relic Ice Cream | 915 | +0.030 | 0.015 | +0.0447 | y |
| relic Mercury Hourglass | 2078 | +0.028 | 0.010 | -0.0009 | n |
| relic Twisted Funnel | 283 | +0.028 | 0.028 | +0.0058 | y |
| relic Centennial Puzzle | 3726 | +0.026 | 0.008 | +0.0386 | y |
| relic Eternal Feather | 2035 | +0.025 | 0.010 | +0.0264 | y |
| relic Intimidating Helmet | 918 | +0.023 | 0.015 | +0.0402 | y |
| relic Bag of Preparation | 3733 | +0.023 | 0.008 | +0.0305 | y |
| relic White Star | 709 | +0.017 | 0.017 | +0.0202 | y |
| relic Pear | 2021 | +0.016 | 0.010 | -0.0009 | n |
| relic Anchor | 3761 | +0.016 | 0.008 | +0.0212 | y |
| relic Bronze Scales | 3690 | +0.015 | 0.008 | -0.0003 | n |
| relic Pendulum | 3782 | +0.012 | 0.008 | +0.0107 | y |
| relic Paper Phrog | 330 | +0.011 | 0.026 | -0.0034 | n |
| relic Molten Egg | 659 | +0.011 | 0.018 | -0.0122 | n |
| relic Tungsten Rod | 830 | +0.010 | 0.016 | +0.0009 | y |
| relic Permafrost | 1998 | +0.010 | 0.010 | +0.0027 | y |
| relic Ornamental Fan | 2056 | +0.010 | 0.010 | +0.0082 | y |
| relic Red Skull | 616 | +0.010 | 0.019 | +0.0052 | y |
| relic Game Piece | 909 | +0.009 | 0.015 | +0.0350 | y |
| relic Vexing Puzzlebox | 900 | +0.007 | 0.015 | +0.0047 | y |
| relic Vajra | 3755 | +0.006 | 0.008 | +0.0038 | y |
| relic Oddly Smooth Stone | 3774 | +0.006 | 0.008 | +0.0009 | y |
| relic Happy Flower | 3836 | +0.006 | 0.007 | +0.0134 | y |
| relic Sparkling Rouge | 2029 | +0.006 | 0.010 | +0.0021 | y |
| relic Funerary Mask | 179 | +0.004 | 0.035 | +0.0113 | y |
| relic Regal Pillow | 3752 | +0.004 | 0.008 | -0.0078 | n |
| relic Strawberry | 3684 | +0.001 | 0.008 | -0.0160 | n |
| relic Tuning Fork | 1931 | +0.001 | 0.010 | +0.0120 | y |
| relic Fencing Manual | 363 | +0.000 | 0.024 | -0.0261 | n |
| relic War Paint | 3655 | +0.000 | 0.008 | -0.0302 | n |
| relic Shuriken | 900 | -0.001 | 0.015 | +0.0041 | n |
| relic Kunai | 941 | -0.002 | 0.015 | +0.0264 | n |
| relic Frozen Egg | 719 | -0.002 | 0.017 | -0.0283 | y |
| relic Candelabra | 1990 | -0.005 | 0.010 | +0.0089 | n |
| relic Snecko Skull | 536 | -0.005 | 0.020 | +0.0190 | n |
| relic Galactic Dust | 189 | -0.005 | 0.034 | -0.0066 | y |
| relic Red Mask | 3681 | -0.005 | 0.008 | -0.0000 | y |
| relic Old Coin | 773 | -0.005 | 0.017 | -0.0278 | y |
| relic Stone Calendar | 909 | -0.005 | 0.015 | -0.0127 | y |
| relic Bone Flute | 321 | -0.007 | 0.026 | +0.0105 | n |
| relic Pen Nib | 2026 | -0.007 | 0.010 | -0.0179 | y |
| relic Nunchaku | 2057 | -0.008 | 0.010 | -0.0064 | y |
| relic Stone Cracker | 2008 | -0.008 | 0.010 | -0.0139 | y |
| relic Petrified Toad | 2045 | -0.008 | 0.010 | -0.0191 | y |
| relic Beating Remnant | 899 | -0.008 | 0.015 | +0.0002 | n |
| relic Strike Dummy | 3826 | -0.009 | 0.007 | -0.0110 | y |
| relic Tiny Mailbox | 1939 | -0.011 | 0.010 | -0.0007 | y |
| relic Symbiotic Virus | 196 | -0.011 | 0.032 | +0.0028 | n |
| relic Art of War | 861 | -0.011 | 0.016 | -0.0043 | y |
| relic Lantern | 3794 | -0.013 | 0.007 | +0.0019 | n |
| relic Gremlin Horn | 1985 | -0.013 | 0.010 | -0.0169 | y |
| relic Planisphere | 1672 | -0.014 | 0.011 | -0.0235 | y |
| relic Potion Belt | 3743 | -0.014 | 0.008 | +0.0030 | n |
| relic Bag of Marbles | 3691 | -0.015 | 0.008 | -0.0083 | y |
| relic Book of Five Rings | 3038 | -0.016 | 0.008 | -0.0205 | y |
| relic Festive Popper | 3701 | -0.016 | 0.008 | -0.0127 | y |
| relic Vambrace | 2060 | -0.016 | 0.010 | -0.0119 | y |
| relic Akabeko | 2070 | -0.017 | 0.010 | -0.0198 | y |
| relic Parrying Shield | 1983 | -0.017 | 0.010 | -0.0020 | y |
| relic White Beast Statue | 776 | -0.017 | 0.016 | -0.0135 | y |
| relic Prayer Wheel | 903 | -0.019 | 0.015 | +0.0090 | n |
| relic Shovel | 704 | -0.019 | 0.017 | -0.0221 | y |
| relic Kusarigama | 1979 | -0.021 | 0.010 | -0.0036 | y |
| relic Letter Opener | 2079 | -0.022 | 0.010 | -0.0080 | y |
| relic Miniature Cannon | 1965 | -0.022 | 0.010 | -0.0113 | y |
| relic Venerable Tea Set | 3723 | -0.022 | 0.008 | -0.0025 | y |
| relic Unsettling Lamp | 919 | -0.023 | 0.015 | +0.0024 | n |
| relic Whetstone | 3722 | -0.024 | 0.008 | -0.0373 | y |
| relic Orichalcum | 1979 | -0.025 | 0.010 | -0.0038 | y |
| relic Reptile Trinket | 2018 | -0.025 | 0.010 | -0.0282 | y |
| relic Blood Vial | 3877 | -0.027 | 0.007 | -0.0301 | y |
| relic Unceasing Top | 866 | -0.031 | 0.016 | -0.0087 | y |
| relic Bowler Hat | 1695 | -0.032 | 0.011 | -0.0255 | y |
| relic Meal Ticket | 3115 | -0.032 | 0.008 | -0.0214 | y |
| relic Amethyst Aubergine | 3215 | -0.034 | 0.008 | -0.0116 | y |
| relic The Courier | 995 | -0.036 | 0.015 | -0.0075 | y |
| relic Ripple Basin | 1934 | -0.036 | 0.010 | -0.0115 | y |
| relic Lasting Candy | 1684 | -0.043 | 0.011 | -0.0343 | y |
| relic Lucky Fysh | 1712 | -0.045 | 0.011 | -0.0164 | y |
| relic Juzu Bracelet | 2983 | -0.045 | 0.008 | -0.0388 | y |
| relic Joss Paper | 1959 | -0.046 | 0.010 | -0.0183 | y |
| relic Girya | 743 | -0.047 | 0.017 | -0.0136 | y |
| relic Book Repair Knife | 170 | -0.079 | 0.036 | -0.0174 | y |

## 4.5 examples (test split)

**IRONCLAD A10 act 1 floor 14, card_reward, hp 46/87, gold 97, run lost; V(now) = 26.1%**  
deck (21): Ascender's Bane, Bash, Bloodletting x2, Burning Pact, Defend x4, Dismantle, Greed, Headbutt, Mangle, Rupture, Strike x5, Taunt, Taunt+  
relics: Burning Blood, Cursed Pearl, Regal Pillow, Centennial Puzzle, Strawberry

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Shrug It Off | 27.2% | +1.1 | 0.44 | 31.6 | yes |
| (skip/leave) | 26.1% | +0.0 | 0.31 | 33.0 |  |
| Perfected Strike | 23.3% | -2.8 | 0.16 | 9.1 |  |
| Sword Boomerang | 20.4% | -5.7 | 0.09 | 6.3 |  |

**IRONCLAD A10 act 2 floor 2, card_reward, hp 55/80, gold 216, run lost; V(now) = 5.6%**  
deck (25): Ascender's Bane, Bash, Blade Dance, Breakthrough, Clumsy, Colossus, Cruelty, Defend x4, Double Energy, Inferno, Shrug It Off x3, Stoke, Strike x4, Thunderclap, Tremble, True Grit, Whirlwind+  
relics: Burning Blood, Kaleidoscope, Happy Flower, Stone Calendar, Gorget, Driftwood

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Burning Pact | 6.7% | +1.1 | 0.53 | 51.5 |  |
| (skip/leave) | 5.6% | -0.0 | 0.27 | 33.0 | yes |
| Cinder | 4.7% | -1.0 | 0.03 | 3.5 |  |
| Perfected Strike | 4.6% | -1.0 | 0.16 | 9.1 |  |

**IRONCLAD A10 act 1 floor 8, card_reward, hp 73/87, gold 217, run lost; V(now) = 18.1%**  
deck (17): Anger, Ascender's Bane, Bash, Bludgeon, Defend x4, Havoc, Headbutt, Second Wind, Strike x5, Whirlwind+  
relics: Burning Blood, Scroll Boxes

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| (skip/leave) | 18.1% | -0.0 | 0.26 | 33.0 |  |
| Taunt | 17.4% | -0.7 | 0.42 | 27.4 | yes |
| Body Slam | 16.7% | -1.4 | 0.09 | 6.6 |  |
| Perfected Strike | 16.3% | -1.8 | 0.22 | 9.1 |  |

**IRONCLAD A10 act 2 floor 12, card_reward, hp 18/91, gold 148, run lost; V(now) = 36.0%**  
deck (28): Ascender's Bane, Blood Wall, Break, Breakthrough, Breakthrough+, Colossus, Defend x4, Feed, Flame Barrier, Havoc, Howl from Beyond, Inferno+, Inflame+, Perfected Strike+ x2, Prowess, Shrug It Off, Spite, Strike x4, Taunt, Tear Asunder, Unrelenting  
relics: Burning Blood, Neow's Sacrifice, Petrified Toad, Vambrace, Oddly Smooth Stone, Unceasing Top, Membership Card, Shuriken, Archaic Tooth, The Chosen Cheese, Daughter of the Wind, Paper Phrog, Mercury Hourglass, Ripple Basin, Red Mask

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| (skip/leave) | 36.0% | +0.0 | 0.50 | 33.0 | yes |
| Cinder | 32.7% | -3.3 | 0.06 | 3.5 |  |
| Perfected Strike | 32.7% | -3.4 | 0.31 | 9.1 |  |
| Setup Strike | 32.0% | -4.0 | 0.14 | 4.3 |  |

**IRONCLAD A10 act 2 floor 16, card_reward, hp 65/80, gold 780, run won; V(now) = 93.6%**  
deck (28): Anger, Ascender's Bane, Ashen Strike+, Bash, Battle Trance+, Body Slam, Body Slam+, Burning Pact, Corruption+, Defend x4, Evil Eye, Feel No Pain, Feel No Pain+, Flame Barrier, Juggernaut+, Lantern Key, Not Yet, Primal Force, Second Wind, Shockwave+, Strike x2, Taunt+, Tremble, Vicious  
relics: Burning Blood, New Leaf, Cloak Clasp, Regal Pillow, Game Piece, Kusarigama, Dusty Tome, Tungsten Rod, Lantern, Gorget

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Barricade | 93.7% | +0.1 | 0.20 | 36.0 | yes |
| (skip/leave) | 93.6% | +0.0 | 0.10 | 33.0 |  |
| Conflagration | 93.1% | -0.5 | 0.26 | 34.5 |  |
| Pyre | 92.9% | -0.7 | 0.44 | 42.0 |  |

**IRONCLAD A10 act 1 floor 5, card_reward, hp 67/80, gold 59, run won; V(now) = 21.3%**  
deck (14): Armaments, Ascender's Bane, Bash, Blood Wall, Defend x4, Dramatic Entrance, Second Wind, Strike x4  
relics: Burning Blood, Lead Paperweight

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Bloodletting | 24.2% | +2.9 | 0.56 | 61.5 | yes |
| (skip/leave) | 21.3% | +0.0 | 0.17 | 33.0 |  |
| Blood Wall | 19.1% | -2.2 | 0.14 | 16.1 |  |
| Molten Fist | 18.6% | -2.7 | 0.12 | 11.0 |  |

**IRONCLAD A10 act 2 floor 1, relic, hp 76/87, gold 437, run lost; V(now) = 40.1%**  
deck (23): Anger, Ascender's Bane, Bash, Bludgeon, Defend x4, Forgotten Ritual, Havoc, Headbutt, Inflame+, Offering, Second Wind, Stone Armor, Strike x5, Taunt+, Tremble, Whirlwind+  
relics: Burning Blood, Scroll Boxes, Gorget, Horn Cleat, Mercury Hourglass, Letter Opener

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Pael's Legion | 46.9% | +6.8 | 0.35 | 55.2 | yes |
| relic Pael's Claw | 45.8% | +5.7 | 0.27 | 27.5 |  |
| relic Pael's Flesh | 42.8% | +2.7 | 0.38 | 34.5 |  |

**IRONCLAD A10 act 1 floor 5, shop, hp 50/80, gold 148, run lost; V(now) = 24.8%**  
deck (12): Anger, Ascender's Bane, Bash, Defend x4, Impervious, Strike x4  
relics: Burning Blood, New Leaf, The Chosen Cheese, Lantern

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| (skip/leave) | 24.8% | +0.0 | 0.01 | 12.0 |  |
| potion Flex Potion | 23.3% | -1.6 | 0.08 | 4.0 |  |
| relic Gorget | 23.3% | -1.6 | 0.09 | 38.9 |  |
| potion Swift Potion | 22.5% | -2.3 | 0.09 | 12.5 | yes |
| Finesse | 22.3% | -2.5 | 0.10 | 35.4 | yes |
| potion Regen Potion | 21.7% | -3.2 | 0.09 | 9.0 |  |
| Bolas | 20.4% | -4.4 | 0.08 | 8.6 |  |
| relic Cauldron | 18.8% | -6.0 | 0.06 | 3.5 |  |
| Taunt | 18.6% | -6.3 | 0.09 | 17.3 |  |
| relic Stone Calendar | 18.5% | -6.4 | 0.07 | 4.9 |  |
| Pillage | 17.9% | -6.9 | 0.06 | 6.4 |  |
| Havoc | 16.3% | -8.6 | 0.05 | 4.1 |  |
| Molten Fist | 16.1% | -8.7 | 0.07 | 6.2 |  |
| Stampede | 13.6% | -11.2 | 0.07 | 7.9 |  |

**IRONCLAD A10 act 2 floor 3, remove, hp 75/80, gold 335, run lost; V(now) = 46.0%**  
deck (24): Armaments+, Ascender's Bane, Battle Trance+, Blood Wall, Break, Defend x4, Flash of Steel, Greed, Hemokinesis, Inferno, Inflame+, Second Wind, Shrug It Off, Stone Armor+, Strike x5, Thrash, Tremble  
relics: Burning Blood, Lead Paperweight, Anchor, Pendulum, Tuning Fork, Bag of Preparation, Archaic Tooth

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| remove Hemokinesis | 60.3% | +14.3 | 0.17 | 2.5 |  |
| remove Strike | 55.7% | +9.8 | 0.16 | 62.2 | yes |
| remove Inferno | 52.9% | +6.9 | 0.10 | 2.0 |  |
| remove Greed | 51.6% | +5.6 | 0.05 | 0.0 |  |
| remove Blood Wall | 50.6% | +4.6 | 0.09 | 0.4 |  |
| remove Ascender's Bane | 49.9% | +4.0 | 0.03 | 0.0 |  |
| remove Defend | 46.7% | +0.7 | 0.08 | 13.5 |  |
| remove Break | 46.4% | +0.4 | 0.03 | 0.0 |  |
| remove Thrash | 45.4% | -0.6 | 0.03 | 0.3 |  |
| remove Tremble | 45.0% | -1.0 | 0.05 | 0.3 |  |
| remove Armaments+ | 44.2% | -1.8 | 0.04 | 0.3 |  |
| remove Flash of Steel | 44.2% | -1.8 | 0.02 | 0.7 |  |
| remove Shrug It Off | 43.9% | -2.1 | 0.04 | 0.7 |  |
| remove Inflame+ | 40.6% | -5.4 | 0.03 | 0.5 |  |
| remove Stone Armor+ | 38.9% | -7.1 | 0.02 | 0.2 |  |
| remove Second Wind | 38.1% | -7.8 | 0.04 | 0.1 |  |
| remove Battle Trance+ | 34.5% | -11.4 | 0.02 | 0.5 |  |

**IRONCLAD A10 act 1 floor 5, event, hp 59/80, gold 143, run lost; V(now) = 17.7%**  
deck (16): Ascender's Bane, Bash, Breakthrough, Clumsy, Defend x4, Flash of Steel, Pommel Strike, Strike x5, Unrelenting  
relics: Burning Blood, Neow's Bones, Lead Paperweight, Stone Humidifier

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| event:ROOM_FULL_OF_CHEESE/SEARCH | 15.9% | -1.8 | - | - | yes |

**IRONCLAD A10 act 1 floor 1, relic, hp 64/80, gold 99, run lost; V(now) = 17.6%**  
deck (11): Ascender's Bane, Bash, Defend x4, Strike x5  
relics: Burning Blood

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Precarious Shears | 18.3% | +0.8 | 0.22 | 23.6 |  |
| relic Scroll Boxes | 15.0% | -2.5 | 0.28 | 22.7 |  |
| relic Kaleidoscope | 15.0% | -2.6 | 0.50 | 44.3 | yes |

**IRONCLAD A10 act 1 floor 3, shop, hp 65/80, gold 113, run lost; V(now) = 21.1%**  
deck (13): Ascender's Bane, Bash, Defend x4, Molten Fist, Pommel Strike, Strike x5  
relics: Burning Blood, Lost Coffer

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Kifuda | 29.2% | +8.1 | 0.09 | 33.1 |  |
| relic Red Skull | 24.5% | +3.4 | 0.07 | 26.0 |  |
| Tremble | 22.7% | +1.6 | 0.09 | 17.2 | yes |
| Prowess | 22.2% | +1.1 | 0.09 | 25.8 |  |
| Drum of Battle | 22.2% | +1.1 | 0.07 | 15.8 |  |
| potion Weak Potion | 21.4% | +0.3 | 0.07 | 7.6 |  |
| Secret Weapon | 21.2% | +0.1 | 0.08 | 2.9 |  |
| (skip/leave) | 21.1% | +0.0 | 0.03 | 12.0 |  |
| Vicious | 20.5% | -0.6 | 0.08 | 18.5 | yes |
| Pillage | 20.4% | -0.7 | 0.07 | 6.4 |  |
| Howl from Beyond | 20.4% | -0.7 | 0.08 | 10.5 |  |
| potion Speed Potion | 20.1% | -1.0 | 0.07 | 2.2 |  |
| potion Dexterity Potion | 20.0% | -1.1 | 0.07 | 6.6 |  |
| relic White Beast Statue | 18.0% | -3.1 | 0.06 | 11.8 |  |

**SILENT A10 act 1 floor 4, card_reward, hp 51/70, gold 13, run won; V(now) = 27.2%**  
deck (14): Ascender's Bane, Defend x4, Deflect, Echoing Slash, Mirage, Neutralize, Reflex, Strike x3, Survivor  
relics: Ring of the Snake, New Leaf

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| (skip/leave) | 27.2% | -0.0 | 0.36 | 31.0 |  |
| Deflect | 27.1% | -0.1 | 0.26 | 17.4 |  |
| Dagger Spray | 21.0% | -6.2 | 0.19 | 6.9 | yes |
| Poisoned Stab | 20.6% | -6.6 | 0.18 | 4.3 |  |

**SILENT A10 act 2 floor 1, relic, hp 62/75, gold 201, run won; V(now) = 47.2%**  
deck (21): Accuracy+, Ascender's Bane, Backflip, Defend x4, Defend+, Fan of Knives, Hidden Daggers, Leading Strike x2, Neutralize+, Piercing Wail, Snakebite+, Storm of Steel, Strike x3, Strike+, Survivor  
relics: Ring of the Snake, Neow's Bones, New Leaf, Neow's Talisman, Happy Flower, Blood Vial, Vajra

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Alchemical Coffer | 53.2% | +6.0 | 0.34 | 24.6 | yes |
| relic Electric Shrymp | 50.8% | +3.6 | 0.34 | 31.4 |  |
| relic Touch of Orobas | 34.9% | -12.3 | 0.33 | 29.7 |  |

**SILENT A10 act 2 floor 8, shop, hp 20/57, gold 158, run lost; V(now) = 16.9%**  
deck (24): Ascender's Bane, Backflip, Blur, Defend x4, Defend+, Discovery, Flechettes, Footwork, Footwork+, Hidden Daggers x2, Neutralize, Normality, Ricochet, Strike x2, Survivor, Tactician x2, The Bomb+, The Hunt  
relics: Ring of the Snake, Neow's Sacrifice, Fresnel Lens, Sparkling Rouge, Old Coin, Happy Flower, Orrery, Vajra, Philosopher's Stone, Daughter of the Wind

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| (skip/leave) | 16.9% | +0.0 | 0.00 | 12.4 |  |
| relic Parrying Shield | 16.4% | -0.5 | 0.08 | 9.0 |  |
| potion Block Potion | 15.7% | -1.2 | 0.08 | 15.9 |  |
| potion Distilled Chaos | 15.5% | -1.4 | 0.08 | 9.7 |  |
| Assassinate | 15.5% | -1.4 | 0.09 | 12.0 |  |
| Impatience | 15.0% | -1.9 | 0.08 | 7.1 |  |
| Expose | 14.7% | -2.2 | 0.09 | 27.0 | yes |
| relic Meal Ticket | 14.6% | -2.3 | 0.07 | 8.6 |  |
| potion Flex Potion | 14.4% | -2.5 | 0.07 | 5.2 |  |
| Infinite Blades | 14.2% | -2.7 | 0.08 | 24.8 |  |
| relic Sling of Courage | 14.1% | -2.8 | 0.08 | 6.9 |  |
| Splash | 13.5% | -3.4 | 0.07 | 11.5 |  |
| Haze | 11.8% | -5.1 | 0.07 | 9.7 |  |
| Poisoned Stab | 9.9% | -7.0 | 0.05 | 2.5 |  |

**SILENT A10 act 1 floor 4, remove, hp 45/70, gold 363, run lost; V(now) = 26.8%**  
deck (14): Ascender's Bane, Defend x5, Neutralize, Noxious Fumes, Strike x5, Survivor  
relics: Ring of the Snake, Golden Pearl

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| remove Strike | 31.5% | +4.7 | 0.72 | 72.0 | yes |
| remove Defend | 27.5% | +0.7 | 0.13 | 7.8 |  |
| remove Ascender's Bane | 27.1% | +0.4 | 0.05 | 0.0 |  |
| remove Neutralize | 24.7% | -2.1 | 0.03 | 0.1 |  |
| remove Noxious Fumes | 24.4% | -2.4 | 0.04 | 0.8 |  |
| remove Survivor | 21.5% | -5.3 | 0.03 | 0.1 |  |

**SILENT A10 act 1 floor 14, event, hp 40/70, gold 132, run lost; V(now) = 19.5%**  
deck (20): Abrasive+, Ascender's Bane, Cloak and Dagger, Defend x5, Dodge and Roll, Echoing Slash, Leading Strike x2, Neutralize, Predator, Prepared, Strike x4, Survivor  
relics: Ring of the Snake, Hefty Tablet, Sword of Stone, Blood Vial, Toxic Egg, Ice Cream

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| event:DROWNING_BEACON/BOTTLE | 15.9% | -3.5 | - | - | yes |

**DEFECT A10 act 1 floor 9, card_reward, hp 35/75, gold 77, run lost; V(now) = 20.0%**  
deck (16): Ascender's Bane, Ball Lightning, Defend x5, Dualcast, Go for the Eyes, Hologram+, Lightning Rod, Strike x4, Zap  
relics: Cracked Core, Large Capsule, Festive Popper, Data Disk, Permafrost

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Trash to Treasure | 22.9% | +2.9 | 0.57 | 41.0 |  |
| (skip/leave) | 20.0% | +0.0 | 0.23 | 26.5 | yes |
| Barrage | 17.0% | -3.0 | 0.10 | 11.5 |  |
| Hotfix | 14.2% | -5.8 | 0.10 | 6.0 |  |

**DEFECT A10 act 1 floor 1, relic, hp 60/75, gold 99, run lost; V(now) = 17.5%**  
deck (11): Ascender's Bane, Defend x4, Dualcast, Strike x4, Zap  
relics: Cracked Core

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Winged Boots | 21.6% | +4.1 | 0.08 | 14.0 |  |
| relic Silken Tress | 16.6% | -0.9 | 0.70 | 70.1 |  |
| relic Lead Paperweight | 15.3% | -2.2 | 0.21 | 36.8 | yes |

**DEFECT A10 act 1 floor 11, shop, hp 57/75, gold 92, run won; V(now) = 39.4%**  
deck (12): Ascender's Bane, Coolheaded, Defend x4, Dualcast, Strike x2, Sunder+, White Noise+, Zap  
relics: Cracked Core, Precarious Shears, Bellows

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| potion Fortifier | 39.5% | +0.1 | 0.07 | 6.8 |  |
| (skip/leave) | 39.4% | +0.0 | 0.11 | 11.2 |  |
| potion Vulnerable Potion | 39.0% | -0.3 | 0.07 | 4.0 |  |
| Compile Driver | 38.4% | -0.9 | 0.07 | 11.0 | yes |
| Boost Away | 37.0% | -2.4 | 0.07 | 26.4 |  |
| Alchemize | 34.9% | -4.5 | 0.06 | 12.5 |  |
| Production | 34.0% | -5.4 | 0.07 | 17.6 |  |
| relic Unsettling Lamp | 33.9% | -5.5 | 0.06 | 4.5 |  |
| potion Power Potion | 33.4% | -6.0 | 0.07 | 26.5 |  |
| Charge Battery | 33.0% | -6.4 | 0.08 | 17.6 |  |
| relic Lava Lamp | 32.9% | -6.5 | 0.05 | 7.6 |  |
| Capacitor | 32.8% | -6.6 | 0.07 | 34.9 |  |
| Gunk Up | 32.2% | -7.2 | 0.07 | 6.8 |  |
| relic Parrying Shield | 31.8% | -7.5 | 0.06 | 6.7 |  |

**DEFECT A10 act 2 floor 7, remove, hp 12/75, gold 292, run lost; V(now) = 3.1%**  
deck (22): Ascender's Bane, Barrage, Chaos, Curse of the Bell, Defend x4, Defragment, Dualcast, Focused Strike, Hologram+, Leap, Normality, Spoils Map, Strike x2, Subroutine, TURBO, Trash to Treasure, White Noise, Zap  
relics: Cracked Core, Hefty Tablet, Blood Vial, Venerable Tea Set, Calling Bell, Potion Belt, Ornamental Fan, Captain's Wheel, Pendulum

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| remove Normality | 7.4% | +4.3 | 0.49 | 94.8 | yes |
| remove Chaos | 5.5% | +2.4 | 0.07 | 3.6 |  |
| remove Focused Strike | 5.1% | +2.0 | 0.12 | 0.8 |  |
| remove Strike | 4.5% | +1.3 | 0.11 | 70.3 |  |
| remove Barrage | 4.4% | +1.3 | 0.05 | 1.0 |  |
| remove Curse of the Bell | 4.2% | +1.1 | 0.02 | 0.3 |  |
| remove Leap | 3.8% | +0.7 | 0.04 | 1.4 |  |
| remove Ascender's Bane | 3.5% | +0.4 | 0.01 | 0.0 |  |
| remove Defend | 3.2% | +0.1 | 0.02 | 9.8 |  |
| remove Zap | 3.2% | +0.0 | 0.01 | 3.4 |  |
| remove White Noise | 3.1% | -0.1 | 0.01 | 0.3 |  |
| remove TURBO | 2.9% | -0.2 | 0.01 | 0.2 |  |
| remove Dualcast | 2.8% | -0.3 | 0.01 | 0.9 |  |
| remove Subroutine | 2.7% | -0.4 | 0.01 | 0.9 |  |
| remove Trash to Treasure | 2.6% | -0.5 | 0.01 | 0.0 |  |
| remove Hologram+ | 2.1% | -1.0 | 0.01 | 0.2 |  |
| remove Defragment | 1.8% | -1.3 | 0.00 | 0.0 |  |
| remove Spoils Map | 0.8% | -2.3 | 0.00 | 0.1 |  |

**DEFECT A10 act 1 floor 14, event, hp 24/75, gold 224, run lost; V(now) = 29.5%**  
deck (19): Abundance, Ascender's Bane, Beam Cell+, Boost Away, Charge Battery, Claw+, Coolheaded, Defend, Defend+ x3, Dualcast+, Glacier, Strike x4, Trash to Treasure, Zap  
relics: Cracked Core, Dowsing Rod, White Star, Art of War, War Paint

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| event:ABYSSAL_BATHS/ABSTAIN | 24.6% | -4.9 | - | - | yes |

## 4.6 changed cards (changed_cards.json: card definition differs between that version and the engine build used for the table)

- v0.113: (none)
- v0.111: Expect a Fight, Forgotten Ritual
- v0.110: Expect a Fight, Forgotten Ritual, Rampage
- v0.109: Expect a Fight, Forgotten Ritual, Rampage, Mangle, Pact's End

rows whose options include a changed card (flag cand_changed): 66798 of 5284931; rows whose deck holds one: 259184. Versions in data: v0.109.0, v0.109.1, v0.110.0, v0.110.1, v0.111.0, v0.113.0
===V113TEST
## v0.113 runs (splits 2), model ../models/v0d/best.pt

| subset | runs | won runs | rows | win% | mean pred% | AUC |
|---|---|---|---|---|---|---|
| all v0.113 | 322 | 96 | 10797 | 42.3 | 44.9 | 0.758 |
| FOOL | 290 | 92 | 9956 | 43.9 | 45.8 | 0.750 |
| other 5 heroes | 32 | 4 | 841 | 23.3 | 34.9 | 0.826 |
| other 5 heroes A8-A10 | 23 | 2 | 594 | 15.5 | 30.0 | 0.726 |
| FOOL A8-A10 | 9 | 2 | 262 | 36.3 | 38.1 | 0.540 |

agreement with v0.113 winners (any ascension; pick-rate baseline from train A10 winners of version groups all):

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 2159 | 38.3 | 39.8 | 35.6 | 24.9 |
| IRONCLAD | card_reward | 19 | 26.3 | 52.6 | 31.6 | 25.0 |
| SILENT | card_reward | 22 | 45.5 | 36.4 | 50.0 | 24.3 |
| DEFECT | card_reward | 27 | 33.3 | 25.9 | 37.0 | 25.0 |
| REGENT | card_reward | 22 | 40.9 | 54.5 | 63.6 | 25.0 |
| FOOL | card_reward | 2069 | 38.3 | 39.8 | 35.1 | 24.9 |
| all | shop | 365 | 22.5 | 23.8 | 20.8 | 13.6 |
| IRONCLAD | shop | 4 | 25.0 | 25.0 | 25.0 | 14.1 |
| SILENT | shop | 4 | 25.0 | 25.0 | 25.0 | 14.3 |
| DEFECT | shop | 5 | 0.0 | 0.0 | 20.0 | 11.4 |
| REGENT | shop | 5 | 0.0 | 20.0 | 20.0 | 8.4 |
| FOOL | shop | 347 | 23.1 | 24.2 | 20.7 | 13.7 |
| all | relic | 288 | 39.2 | 49.3 | 37.2 | 33.3 |
| IRONCLAD | relic | 3 | 33.3 | 66.7 | 66.7 | 33.3 |
| SILENT | relic | 3 | 66.7 | 33.3 | 33.3 | 33.3 |
| DEFECT | relic | 3 | 66.7 | 0.0 | 66.7 | 33.3 |
| REGENT | relic | 3 | 66.7 | 66.7 | 33.3 | 33.3 |
| FOOL | relic | 276 | 38.4 | 49.6 | 36.6 | 33.3 |
| all | remove | 243 | 22.6 | 48.1 | 56.4 | 7.0 |
| SILENT | remove | 3 | 66.7 | 100.0 | 100.0 | 9.0 |
| DEFECT | remove | 3 | 33.3 | 66.7 | 66.7 | 5.1 |
| REGENT | remove | 5 | 40.0 | 40.0 | 40.0 | 6.7 |
| FOOL | remove | 232 | 21.6 | 47.4 | 56.0 | 7.1 |

same, A8-A10 winners only:

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 88 | 44.3 | 51.1 | 46.6 | 24.9 |
| IRONCLAD | card_reward | 19 | 26.3 | 52.6 | 31.6 | 25.0 |
| REGENT | card_reward | 22 | 40.9 | 54.5 | 63.6 | 25.0 |
| FOOL | card_reward | 47 | 53.2 | 48.9 | 44.7 | 24.9 |
| all | shop | 17 | 11.8 | 17.6 | 17.6 | 12.5 |
| IRONCLAD | shop | 4 | 25.0 | 25.0 | 25.0 | 14.1 |
| REGENT | shop | 5 | 0.0 | 20.0 | 20.0 | 8.4 |
| FOOL | shop | 8 | 12.5 | 12.5 | 12.5 | 14.3 |
| all | relic | 12 | 41.7 | 58.3 | 58.3 | 33.3 |
| IRONCLAD | relic | 3 | 33.3 | 66.7 | 66.7 | 33.3 |
| REGENT | relic | 3 | 66.7 | 66.7 | 33.3 | 33.3 |
| FOOL | relic | 6 | 33.3 | 50.0 | 66.7 | 33.3 |
| all | remove | 9 | 22.2 | 33.3 | 66.7 | 6.4 |
| REGENT | remove | 5 | 40.0 | 40.0 | 40.0 | 6.7 |
| FOOL | remove | 4 | 0.0 | 25.0 | 100.0 | 6.0 |
