0.5349 0.5154 0.5101 0.5075 0.5064 0.5063 0.5055 0.5066 0.5065 0.5062 0.5067 0.5065 0.5068 0.5068 0.5072 0.5073 0.5073 
## 4.1 win head on test rows (after-state of the chosen option)

| subset | rows | win% | mean pred% | AUC V(after) | AUC V(base) |
|---|---|---|---|---|---|
| all | 530593 | 35.4 | 35.5 | 0.792 | 0.789 |
| A10 | 284174 | 31.5 | 31.4 | 0.783 | 0.779 |
| IRONCLAD | 125326 | 35.8 | 36.0 | 0.799 | 0.795 |
| IRONCLAD A10 | 71428 | 30.9 | 31.3 | 0.784 | 0.779 |
| SILENT | 134537 | 37.5 | 36.8 | 0.796 | 0.793 |
| SILENT A10 | 76686 | 34.3 | 33.4 | 0.786 | 0.783 |
| DEFECT | 92780 | 32.0 | 31.0 | 0.798 | 0.795 |
| DEFECT A10 | 49102 | 26.4 | 25.5 | 0.784 | 0.780 |
| REGENT | 87821 | 34.4 | 35.6 | 0.778 | 0.775 |
| REGENT A10 | 46837 | 32.9 | 32.8 | 0.775 | 0.772 |
| NECROBINDER | 80173 | 35.3 | 37.0 | 0.786 | 0.783 |
| NECROBINDER A10 | 39901 | 31.6 | 33.5 | 0.773 | 0.769 |
| FOOL | 9956 | 43.9 | 42.9 | 0.748 | 0.745 |
| FOOL A10 | 220 | 43.2 | 39.4 | 0.505 | 0.509 |
| card_reward | 268467 | 34.6 | 34.6 | 0.792 | 0.789 |
| card_reward A10 | 144210 | 30.8 | 30.7 | 0.783 | 0.780 |
| shop | 38981 | 36.3 | 36.2 | 0.809 | 0.807 |
| shop A10 | 20286 | 32.0 | 32.0 | 0.800 | 0.797 |
| relic | 36399 | 32.0 | 33.2 | 0.755 | 0.750 |
| relic A10 | 19517 | 28.3 | 29.4 | 0.736 | 0.725 |
| relic_rand | 94056 | 39.3 | 38.8 | 0.797 | 0.796 |
| relic_rand A10 | 52308 | 35.1 | 34.2 | 0.787 | 0.785 |
| remove | 20045 | 41.6 | 43.4 | 0.808 | 0.808 |
| remove A10 | 9785 | 37.0 | 38.9 | 0.806 | 0.806 |
| event | 72645 | 33.0 | 33.4 | 0.781 | 0.778 |
| event A10 | 38068 | 29.0 | 29.4 | 0.770 | 0.768 |
| act 1 A10 | 150257 | 21.1 | 21.1 | 0.687 | 0.677 |
| act 2 A10 | 88925 | 35.3 | 35.1 | 0.778 | 0.776 |
| act 3 A10 | 44989 | 58.7 | 58.9 | 0.798 | 0.797 |

### calibration (test, all rows / A10 rows; 10 bins by predicted)

| bin | pred% all | actual% all | n all | pred% A10 | actual% A10 | n A10 |
|---|---|---|---|---|---|---|
| 0 | 5.9 | 6.0 | 53060 | 6.0 | 5.8 | 30430 |
| 1 | 11.8 | 11.8 | 53059 | 11.9 | 11.8 | 36521 |
| 2 | 16.6 | 16.8 | 53059 | 16.6 | 16.8 | 38561 |
| 3 | 21.1 | 21.3 | 53059 | 21.0 | 21.4 | 35811 |
| 4 | 25.9 | 25.5 | 53059 | 25.8 | 25.8 | 28429 |
| 5 | 31.5 | 31.9 | 53060 | 31.4 | 33.1 | 22894 |
| 6 | 39.1 | 39.7 | 53058 | 39.2 | 40.6 | 22193 |
| 7 | 50.4 | 49.9 | 53059 | 50.5 | 50.0 | 24578 |
| 8 | 66.2 | 65.5 | 53060 | 66.1 | 64.9 | 24431 |
| 9 | 86.7 | 85.6 | 53060 | 86.0 | 84.6 | 20326 |

## 4.2 agreement with human A10 winners (test split)

top-1 of each method counted as agreeing when it is (one of) the option(s) the human took; shop: candidates = shelf items + leave, agreeing = top-1 in the bought set (leave if nothing bought).

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 44473 | 47.4 | 51.7 | 51.5 | 24.9 |
| IRONCLAD | card_reward | 10949 | 48.7 | 51.0 | 50.4 | 24.9 |
| SILENT | card_reward | 13190 | 49.8 | 54.8 | 53.9 | 24.9 |
| DEFECT | card_reward | 6464 | 42.8 | 48.3 | 48.4 | 24.8 |
| REGENT | card_reward | 7547 | 44.1 | 48.7 | 49.1 | 24.9 |
| NECROBINDER | card_reward | 6276 | 48.6 | 53.8 | 54.5 | 24.9 |
| FOOL | card_reward | 47 | 44.7 | 53.2 | 44.7 | 24.9 |
| all | shop | 6486 | 21.6 | 32.8 | 41.7 | 14.2 |
| IRONCLAD | shop | 1572 | 21.7 | 32.3 | 42.9 | 14.4 |
| SILENT | shop | 1919 | 21.0 | 37.3 | 44.0 | 13.8 |
| DEFECT | shop | 933 | 21.9 | 27.8 | 38.5 | 14.4 |
| REGENT | shop | 1139 | 21.9 | 30.1 | 40.6 | 14.2 |
| NECROBINDER | shop | 915 | 22.5 | 33.3 | 39.8 | 14.3 |
| FOOL | shop | 8 | 12.5 | 12.5 | 12.5 | 14.3 |
| all | relic | 5520 | 40.4 | 49.9 | 54.3 | 33.3 |
| IRONCLAD | relic | 1362 | 40.7 | 52.6 | 55.6 | 33.3 |
| SILENT | relic | 1608 | 39.6 | 50.6 | 54.3 | 33.3 |
| DEFECT | relic | 801 | 39.6 | 47.3 | 52.9 | 33.3 |
| REGENT | relic | 957 | 42.4 | 48.1 | 51.5 | 33.3 |
| NECROBINDER | relic | 786 | 40.2 | 48.7 | 56.7 | 33.3 |
| FOOL | relic | 6 | 33.3 | 50.0 | 66.7 | 33.3 |
| all | remove | 3622 | 29.9 | 59.1 | 77.9 | 6.2 |
| IRONCLAD | remove | 851 | 28.0 | 42.9 | 71.7 | 6.3 |
| SILENT | remove | 1088 | 29.4 | 54.5 | 83.5 | 6.2 |
| DEFECT | remove | 506 | 30.8 | 72.3 | 78.1 | 6.0 |
| REGENT | remove | 637 | 37.4 | 66.4 | 76.5 | 6.2 |
| NECROBINDER | remove | 536 | 24.6 | 73.5 | 78.2 | 6.5 |
| FOOL | remove | 4 | 0.0 | 25.0 | 100.0 | 6.0 |

## 4.3 confounding check: card rewards at A10 (val + test), per card

raw = win% when picked - win% when offered and not picked; strat = same gap inside deciles of the model's V(s) (state strength), weighted by offers; model = mean V(s+card) - V(s) over offers. Cards with >= 300 held-out A10 offers.

| char | cards | spearman(raw, strat) | spearman(raw, model) | spearman(strat, model) | mean raw | mean strat | mean model | share sign(raw)==sign(strat) |
|---|---|---|---|---|---|---|---|---|
| IRONCLAD | 100 | 0.73 | 0.71 | 0.57 | -0.060 | -0.016 | -0.005 | 0.83 |
| SILENT | 100 | 0.79 | 0.77 | 0.60 | -0.065 | -0.018 | -0.008 | 0.77 |
| DEFECT | 99 | 0.77 | 0.56 | 0.50 | -0.035 | -0.008 | +0.001 | 0.75 |
| REGENT | 99 | 0.81 | 0.69 | 0.61 | -0.046 | -0.005 | -0.002 | 0.75 |
| NECROBINDER | 95 | 0.82 | 0.71 | 0.61 | -0.059 | -0.016 | -0.003 | 0.82 |

IRONCLAD A10: top 8 / bottom 5 cards by raw gap (offers, pick%, raw, strat, model; win-rate points)

| card | offers | human pick% | raw | strat | model |
|---|---|---|---|---|---|
| Dark Embrace | 858 | 37.3 | +0.145 | +0.065 | +0.035 |
| Barricade | 840 | 28.0 | +0.137 | +0.089 | +0.018 |
| Feel No Pain | 1877 | 38.1 | +0.135 | +0.037 | +0.038 |
| Offering | 811 | 71.9 | +0.134 | +0.085 | +0.060 |
| Stoke | 842 | 49.5 | +0.100 | +0.087 | +0.066 |
| Burning Pact | 1792 | 44.3 | +0.093 | +0.052 | +0.017 |
| Pommel Strike+ | 606 | 61.9 | +0.080 | +0.048 | +0.034 |
| Impervious | 751 | 39.1 | +0.079 | +0.022 | +0.026 |
| Iron Wave | 5120 | 5.5 | -0.167 | -0.037 | -0.036 |
| Setup Strike+ | 592 | 12.5 | -0.183 | -0.126 | -0.013 |
| Cinder+ | 597 | 6.2 | -0.209 | +0.123 | -0.075 |
| Iron Wave+ | 553 | 7.1 | -0.228 | -0.238 | -0.040 |
| Breakthrough+ | 571 | 16.5 | -0.256 | -0.062 | -0.019 |

SILENT A10: top 8 / bottom 5 cards by raw gap (offers, pick%, raw, strat, model; win-rate points)

| card | offers | human pick% | raw | strat | model |
|---|---|---|---|---|---|
| Afterimage | 923 | 76.3 | +0.142 | +0.088 | +0.107 |
| Well-Laid Plans | 947 | 52.5 | +0.114 | +0.082 | +0.062 |
| Backflip+ | 713 | 62.3 | +0.102 | +0.058 | +0.023 |
| Deflect+ | 675 | 43.6 | +0.100 | +0.033 | +0.018 |
| Tools of the Trade | 871 | 53.2 | +0.092 | +0.080 | +0.049 |
| Footwork | 2082 | 78.0 | +0.079 | +0.110 | +0.035 |
| Prepared+ | 702 | 67.5 | +0.068 | +0.041 | +0.050 |
| Adrenaline | 899 | 73.2 | +0.065 | +0.063 | +0.054 |
| Memento Mori | 1991 | 4.1 | -0.193 | -0.125 | -0.050 |
| Strangle | 1920 | 12.7 | -0.201 | -0.107 | -0.037 |
| Master Planner | 909 | 15.3 | -0.212 | -0.168 | -0.062 |
| Dagger Spray+ | 686 | 12.4 | -0.236 | +0.016 | -0.036 |
| Flick-Flack+ | 704 | 9.5 | -0.336 | -0.039 | -0.033 |

DEFECT A10: top 8 / bottom 5 cards by raw gap (offers, pick%, raw, strat, model; win-rate points)

| card | offers | human pick% | raw | strat | model |
|---|---|---|---|---|---|
| Overclock | 1288 | 52.3 | +0.102 | +0.056 | +0.033 |
| Hotfix+ | 428 | 25.9 | +0.086 | +0.048 | -0.026 |
| Buffer | 592 | 40.2 | +0.084 | +0.075 | +0.037 |
| Iteration | 1297 | 25.1 | +0.080 | +0.007 | +0.021 |
| Machine Learning | 614 | 56.0 | +0.073 | +0.016 | +0.039 |
| Supercritical | 583 | 39.5 | +0.072 | +0.034 | +0.032 |
| Beam Cell+ | 412 | 27.2 | +0.072 | +0.081 | +0.001 |
| Multi-Cast | 554 | 10.5 | +0.067 | +0.053 | -0.031 |
| Consuming Shadow | 566 | 12.0 | -0.174 | -0.186 | -0.040 |
| Chaos | 1235 | 9.8 | -0.176 | -0.118 | -0.063 |
| Focused Strike | 3781 | 8.0 | -0.177 | -0.113 | -0.046 |
| Momentum Strike+ | 371 | 12.4 | -0.263 | -0.250 | +0.004 |
| Ball Lightning+ | 410 | 11.2 | -0.273 | -0.074 | -0.045 |

## 4.4 random relics (elite / treasure rooms; val + test)

obs = win% of runs given R - win% of the stratum (char x act x source); model = mean over those rows of [V(s+R) - V(s)] minus the stratum mean of the same quantity. Relics with >= 150 held-out rows.

relics: 106; sign agreement all 0.76; sign agreement where |obs| > 2 SE (45 relics) 0.98; spearman(obs, model) 0.73

| relic | rows | obs gap | SE | model gap | same sign |
|---|---|---|---|---|---|
| relic Sword of Jade | 845 | +0.134 | 0.017 | +0.0723 | y |
| relic Lizard Tail | 865 | +0.105 | 0.016 | +0.0409 | y |
| relic Mummified Hand | 884 | +0.100 | 0.016 | +0.0796 | y |
| relic Data Disk | 376 | +0.071 | 0.023 | +0.0584 | y |
| relic Sturdy Clamp | 857 | +0.067 | 0.016 | +0.0411 | y |
| relic Cloak Clasp | 946 | +0.063 | 0.015 | +0.0491 | y |
| relic Pocketwatch | 913 | +0.060 | 0.015 | +0.0634 | y |
| relic Bellows | 967 | +0.060 | 0.015 | +0.0316 | y |
| relic Horn Cleat | 1926 | +0.057 | 0.011 | +0.0312 | y |
| relic Rainbow Ring | 948 | +0.053 | 0.015 | +0.0365 | y |
| relic Tingsha | 294 | +0.052 | 0.027 | -0.0134 | n |
| relic Meat on the Bone | 960 | +0.049 | 0.015 | +0.0096 | y |
| relic Gambling Chip | 921 | +0.047 | 0.015 | +0.0279 | y |
| relic Toxic Egg | 620 | +0.044 | 0.019 | +0.0162 | y |
| relic Pantograph | 2022 | +0.043 | 0.010 | +0.0380 | y |
| relic Mango | 906 | +0.042 | 0.015 | -0.0085 | n |
| relic Captain's Wheel | 951 | +0.042 | 0.015 | +0.0044 | y |
| relic Gold-Plated Cables | 205 | +0.042 | 0.032 | -0.0045 | n |
| relic Self-Forming Clay | 309 | +0.041 | 0.027 | +0.0326 | y |
| relic Chandelier | 871 | +0.039 | 0.016 | +0.0134 | y |
| relic Regalite | 174 | +0.036 | 0.035 | +0.0118 | y |
| relic Razor Tooth | 905 | +0.031 | 0.015 | +0.0246 | y |
| relic Gorget | 3824 | +0.031 | 0.007 | +0.0300 | y |
| relic Ice Cream | 915 | +0.030 | 0.015 | +0.0559 | y |
| relic Mercury Hourglass | 2078 | +0.028 | 0.010 | +0.0006 | y |
| relic Twisted Funnel | 283 | +0.028 | 0.028 | +0.0145 | y |
| relic Centennial Puzzle | 3726 | +0.026 | 0.008 | +0.0366 | y |
| relic Eternal Feather | 2035 | +0.025 | 0.010 | +0.0247 | y |
| relic Intimidating Helmet | 918 | +0.023 | 0.015 | +0.0434 | y |
| relic Bag of Preparation | 3733 | +0.023 | 0.008 | +0.0241 | y |
| relic White Star | 709 | +0.017 | 0.017 | +0.0065 | y |
| relic Pear | 2021 | +0.016 | 0.010 | +0.0014 | y |
| relic Anchor | 3761 | +0.016 | 0.008 | +0.0260 | y |
| relic Bronze Scales | 3690 | +0.015 | 0.008 | -0.0082 | n |
| relic Pendulum | 3782 | +0.012 | 0.008 | +0.0158 | y |
| relic Paper Phrog | 330 | +0.011 | 0.026 | +0.0026 | y |
| relic Molten Egg | 659 | +0.011 | 0.018 | -0.0174 | n |
| relic Tungsten Rod | 830 | +0.010 | 0.016 | -0.0012 | n |
| relic Permafrost | 1998 | +0.010 | 0.010 | -0.0072 | n |
| relic Ornamental Fan | 2056 | +0.010 | 0.010 | +0.0153 | y |
| relic Red Skull | 616 | +0.010 | 0.019 | +0.0152 | y |
| relic Game Piece | 909 | +0.009 | 0.015 | +0.0389 | y |
| relic Vexing Puzzlebox | 900 | +0.007 | 0.015 | +0.0097 | y |
| relic Vajra | 3755 | +0.006 | 0.008 | +0.0025 | y |
| relic Oddly Smooth Stone | 3774 | +0.006 | 0.008 | +0.0013 | y |
| relic Happy Flower | 3836 | +0.006 | 0.007 | +0.0165 | y |
| relic Sparkling Rouge | 2029 | +0.006 | 0.010 | +0.0041 | y |
| relic Funerary Mask | 179 | +0.004 | 0.035 | -0.0016 | n |
| relic Regal Pillow | 3752 | +0.004 | 0.008 | -0.0044 | n |
| relic Strawberry | 3684 | +0.001 | 0.008 | -0.0193 | n |
| relic Tuning Fork | 1931 | +0.001 | 0.010 | +0.0085 | y |
| relic Fencing Manual | 363 | +0.000 | 0.024 | -0.0223 | n |
| relic War Paint | 3655 | +0.000 | 0.008 | -0.0232 | n |
| relic Shuriken | 900 | -0.001 | 0.015 | +0.0135 | n |
| relic Kunai | 941 | -0.002 | 0.015 | +0.0385 | n |
| relic Frozen Egg | 719 | -0.002 | 0.017 | -0.0266 | y |
| relic Candelabra | 1990 | -0.005 | 0.010 | +0.0147 | n |
| relic Snecko Skull | 536 | -0.005 | 0.020 | +0.0118 | n |
| relic Galactic Dust | 189 | -0.005 | 0.034 | -0.0080 | y |
| relic Red Mask | 3681 | -0.005 | 0.008 | +0.0032 | n |
| relic Old Coin | 773 | -0.005 | 0.017 | -0.0250 | y |
| relic Stone Calendar | 909 | -0.005 | 0.015 | -0.0171 | y |
| relic Bone Flute | 321 | -0.007 | 0.026 | +0.0200 | n |
| relic Pen Nib | 2026 | -0.007 | 0.010 | -0.0080 | y |
| relic Nunchaku | 2057 | -0.008 | 0.010 | -0.0166 | y |
| relic Stone Cracker | 2008 | -0.008 | 0.010 | -0.0093 | y |
| relic Petrified Toad | 2045 | -0.008 | 0.010 | -0.0212 | y |
| relic Beating Remnant | 899 | -0.008 | 0.015 | +0.0003 | n |
| relic Strike Dummy | 3826 | -0.009 | 0.007 | -0.0166 | y |
| relic Tiny Mailbox | 1939 | -0.011 | 0.010 | -0.0008 | y |
| relic Symbiotic Virus | 196 | -0.011 | 0.032 | +0.0004 | n |
| relic Art of War | 861 | -0.011 | 0.016 | +0.0012 | n |
| relic Lantern | 3794 | -0.013 | 0.007 | +0.0006 | n |
| relic Gremlin Horn | 1985 | -0.013 | 0.010 | -0.0236 | y |
| relic Planisphere | 1672 | -0.014 | 0.011 | -0.0251 | y |
| relic Potion Belt | 3743 | -0.014 | 0.008 | +0.0075 | n |
| relic Bag of Marbles | 3691 | -0.015 | 0.008 | -0.0128 | y |
| relic Book of Five Rings | 3038 | -0.016 | 0.008 | -0.0186 | y |
| relic Festive Popper | 3701 | -0.016 | 0.008 | -0.0145 | y |
| relic Vambrace | 2060 | -0.016 | 0.010 | -0.0076 | y |
| relic Akabeko | 2070 | -0.017 | 0.010 | -0.0189 | y |
| relic Parrying Shield | 1983 | -0.017 | 0.010 | -0.0093 | y |
| relic White Beast Statue | 776 | -0.017 | 0.016 | -0.0192 | y |
| relic Prayer Wheel | 903 | -0.019 | 0.015 | +0.0001 | n |
| relic Shovel | 704 | -0.019 | 0.017 | -0.0203 | y |
| relic Kusarigama | 1979 | -0.021 | 0.010 | -0.0156 | y |
| relic Letter Opener | 2079 | -0.022 | 0.010 | -0.0054 | y |
| relic Miniature Cannon | 1965 | -0.022 | 0.010 | -0.0030 | y |
| relic Venerable Tea Set | 3723 | -0.022 | 0.008 | -0.0120 | y |
| relic Unsettling Lamp | 919 | -0.023 | 0.015 | +0.0025 | n |
| relic Whetstone | 3722 | -0.024 | 0.008 | -0.0339 | y |
| relic Orichalcum | 1979 | -0.025 | 0.010 | -0.0035 | y |
| relic Reptile Trinket | 2018 | -0.025 | 0.010 | -0.0237 | y |
| relic Blood Vial | 3877 | -0.027 | 0.007 | -0.0295 | y |
| relic Unceasing Top | 866 | -0.031 | 0.016 | -0.0192 | y |
| relic Bowler Hat | 1695 | -0.032 | 0.011 | -0.0316 | y |
| relic Meal Ticket | 3115 | -0.032 | 0.008 | -0.0165 | y |
| relic Amethyst Aubergine | 3215 | -0.034 | 0.008 | -0.0106 | y |
| relic The Courier | 995 | -0.036 | 0.015 | -0.0027 | y |
| relic Ripple Basin | 1934 | -0.036 | 0.010 | -0.0098 | y |
| relic Lasting Candy | 1684 | -0.043 | 0.011 | -0.0343 | y |
| relic Lucky Fysh | 1712 | -0.045 | 0.011 | -0.0129 | y |
| relic Juzu Bracelet | 2983 | -0.045 | 0.008 | -0.0341 | y |
| relic Joss Paper | 1959 | -0.046 | 0.010 | -0.0216 | y |
| relic Girya | 743 | -0.047 | 0.017 | -0.0141 | y |
| relic Book Repair Knife | 170 | -0.079 | 0.036 | -0.0123 | y |

## 4.5 examples (test split)

**IRONCLAD A10 act 1 floor 14, card_reward, hp 46/87, gold 97, run lost; V(now) = 18.8%**  
deck (21): Ascender's Bane, Bash, Bloodletting x2, Burning Pact, Defend x4, Dismantle, Greed, Headbutt, Mangle, Rupture, Strike x5, Taunt, Taunt+  
relics: Burning Blood, Cursed Pearl, Regal Pillow, Centennial Puzzle, Strawberry

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Shrug It Off | 19.6% | +0.8 | 0.39 | 31.6 | yes |
| (skip/leave) | 18.8% | +0.0 | 0.31 | 33.0 |  |
| Perfected Strike | 15.7% | -3.1 | 0.20 | 9.1 |  |
| Sword Boomerang | 13.6% | -5.2 | 0.09 | 6.3 |  |

**IRONCLAD A10 act 2 floor 2, card_reward, hp 55/80, gold 216, run lost; V(now) = 3.3%**  
deck (25): Ascender's Bane, Bash, Blade Dance, Breakthrough, Clumsy, Colossus, Cruelty, Defend x4, Double Energy, Inferno, Shrug It Off x3, Stoke, Strike x4, Thunderclap, Tremble, True Grit, Whirlwind+  
relics: Burning Blood, Kaleidoscope, Happy Flower, Stone Calendar, Gorget, Driftwood

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Burning Pact | 4.0% | +0.6 | 0.48 | 51.5 |  |
| (skip/leave) | 3.3% | -0.0 | 0.29 | 33.0 | yes |
| Cinder | 3.0% | -0.4 | 0.03 | 3.5 |  |
| Perfected Strike | 2.9% | -0.4 | 0.20 | 9.1 |  |

**IRONCLAD A10 act 1 floor 8, card_reward, hp 73/87, gold 217, run lost; V(now) = 17.1%**  
deck (17): Anger, Ascender's Bane, Bash, Bludgeon, Defend x4, Havoc, Headbutt, Second Wind, Strike x5, Whirlwind+  
relics: Burning Blood, Scroll Boxes

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| (skip/leave) | 17.1% | +0.0 | 0.25 | 33.0 |  |
| Taunt | 16.4% | -0.8 | 0.46 | 27.4 | yes |
| Perfected Strike | 15.5% | -1.6 | 0.22 | 9.1 |  |
| Body Slam | 14.2% | -2.9 | 0.07 | 6.6 |  |

**IRONCLAD A10 act 2 floor 12, card_reward, hp 18/91, gold 148, run lost; V(now) = 41.8%**  
deck (28): Ascender's Bane, Blood Wall, Break, Breakthrough, Breakthrough+, Colossus, Defend x4, Feed, Flame Barrier, Havoc, Howl from Beyond, Inferno+, Inflame+, Perfected Strike+ x2, Prowess, Shrug It Off, Spite, Strike x4, Taunt, Tear Asunder, Unrelenting  
relics: Burning Blood, Neow's Sacrifice, Petrified Toad, Vambrace, Oddly Smooth Stone, Unceasing Top, Membership Card, Shuriken, Archaic Tooth, The Chosen Cheese, Daughter of the Wind, Paper Phrog, Mercury Hourglass, Ripple Basin, Red Mask

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| (skip/leave) | 41.8% | -0.0 | 0.46 | 33.0 | yes |
| Cinder | 40.0% | -1.9 | 0.07 | 3.5 |  |
| Setup Strike | 38.6% | -3.3 | 0.17 | 4.3 |  |
| Perfected Strike | 38.0% | -3.8 | 0.30 | 9.1 |  |

**IRONCLAD A10 act 2 floor 16, card_reward, hp 65/80, gold 780, run won; V(now) = 94.2%**  
deck (28): Anger, Ascender's Bane, Ashen Strike+, Bash, Battle Trance+, Body Slam, Body Slam+, Burning Pact, Corruption+, Defend x4, Evil Eye, Feel No Pain, Feel No Pain+, Flame Barrier, Juggernaut+, Lantern Key, Not Yet, Primal Force, Second Wind, Shockwave+, Strike x2, Taunt+, Tremble, Vicious  
relics: Burning Blood, New Leaf, Cloak Clasp, Regal Pillow, Game Piece, Kusarigama, Dusty Tome, Tungsten Rod, Lantern, Gorget

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Barricade | 94.5% | +0.3 | 0.22 | 36.0 | yes |
| (skip/leave) | 94.2% | +0.0 | 0.15 | 33.0 |  |
| Conflagration | 93.8% | -0.5 | 0.27 | 34.5 |  |
| Pyre | 93.5% | -0.7 | 0.36 | 42.0 |  |

**IRONCLAD A10 act 1 floor 5, card_reward, hp 67/80, gold 59, run won; V(now) = 27.6%**  
deck (14): Armaments, Ascender's Bane, Bash, Blood Wall, Defend x4, Dramatic Entrance, Second Wind, Strike x4  
relics: Burning Blood, Lead Paperweight

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Bloodletting | 28.1% | +0.5 | 0.55 | 61.5 | yes |
| (skip/leave) | 27.6% | +0.0 | 0.17 | 33.0 |  |
| Blood Wall | 25.6% | -2.0 | 0.16 | 16.1 |  |
| Molten Fist | 23.8% | -3.8 | 0.12 | 11.0 |  |

**IRONCLAD A10 act 2 floor 1, relic, hp 76/87, gold 437, run lost; V(now) = 48.1%**  
deck (23): Anger, Ascender's Bane, Bash, Bludgeon, Defend x4, Forgotten Ritual, Havoc, Headbutt, Inflame+, Offering, Second Wind, Stone Armor, Strike x5, Taunt+, Tremble, Whirlwind+  
relics: Burning Blood, Scroll Boxes, Gorget, Horn Cleat, Mercury Hourglass, Letter Opener

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Pael's Claw | 53.8% | +5.7 | 0.29 | 27.5 |  |
| relic Pael's Legion | 52.7% | +4.7 | 0.36 | 55.2 | yes |
| relic Pael's Flesh | 47.9% | -0.1 | 0.34 | 34.5 |  |

**IRONCLAD A10 act 1 floor 5, shop, hp 50/80, gold 148, run lost; V(now) = 30.4%**  
deck (12): Anger, Ascender's Bane, Bash, Defend x4, Impervious, Strike x4  
relics: Burning Blood, New Leaf, The Chosen Cheese, Lantern

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| potion Regen Potion | 34.1% | +3.7 | 0.08 | 9.0 |  |
| relic Gorget | 33.1% | +2.7 | 0.05 | 38.9 |  |
| Finesse | 33.0% | +2.6 | 0.17 | 35.4 | yes |
| potion Flex Potion | 32.8% | +2.3 | 0.08 | 4.0 |  |
| Bolas | 32.5% | +2.1 | 0.12 | 8.6 |  |
| (skip/leave) | 30.4% | -0.0 | 0.08 | 12.0 |  |
| potion Swift Potion | 30.2% | -0.2 | 0.06 | 12.5 | yes |
| relic Cauldron | 30.2% | -0.2 | 0.02 | 3.5 |  |
| Taunt | 29.7% | -0.7 | 0.14 | 17.3 |  |
| relic Stone Calendar | 28.6% | -1.8 | 0.04 | 4.9 |  |
| Pillage | 27.8% | -2.6 | 0.05 | 6.4 |  |
| Havoc | 26.0% | -4.4 | 0.01 | 4.1 |  |
| Molten Fist | 25.3% | -5.1 | 0.04 | 6.2 |  |
| Stampede | 19.4% | -11.0 | 0.06 | 7.9 |  |

**IRONCLAD A10 act 2 floor 3, remove, hp 75/80, gold 335, run lost; V(now) = 40.9%**  
deck (24): Armaments+, Ascender's Bane, Battle Trance+, Blood Wall, Break, Defend x4, Flash of Steel, Greed, Hemokinesis, Inferno, Inflame+, Second Wind, Shrug It Off, Stone Armor+, Strike x5, Thrash, Tremble  
relics: Burning Blood, Lead Paperweight, Anchor, Pendulum, Tuning Fork, Bag of Preparation, Archaic Tooth

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| remove Hemokinesis | 51.4% | +10.5 | 0.14 | 2.5 |  |
| remove Strike | 47.7% | +6.8 | 0.12 | 62.2 | yes |
| remove Greed | 45.8% | +4.9 | 0.06 | 0.0 |  |
| remove Inferno | 44.5% | +3.6 | 0.08 | 2.0 |  |
| remove Blood Wall | 43.5% | +2.6 | 0.08 | 0.4 |  |
| remove Ascender's Bane | 42.3% | +1.4 | 0.04 | 0.0 |  |
| remove Armaments+ | 41.8% | +0.9 | 0.05 | 0.3 |  |
| remove Thrash | 41.4% | +0.5 | 0.04 | 0.3 |  |
| remove Tremble | 41.4% | +0.5 | 0.05 | 0.3 |  |
| remove Defend | 41.0% | +0.1 | 0.08 | 13.5 |  |
| remove Break | 40.0% | -0.9 | 0.03 | 0.0 |  |
| remove Shrug It Off | 39.8% | -1.1 | 0.05 | 0.7 |  |
| remove Flash of Steel | 38.1% | -2.8 | 0.03 | 0.7 |  |
| remove Inflame+ | 36.7% | -4.2 | 0.04 | 0.5 |  |
| remove Stone Armor+ | 35.5% | -5.4 | 0.03 | 0.2 |  |
| remove Second Wind | 33.4% | -7.5 | 0.05 | 0.1 |  |
| remove Battle Trance+ | 30.6% | -10.3 | 0.03 | 0.5 |  |

**IRONCLAD A10 act 1 floor 5, event, hp 59/80, gold 143, run lost; V(now) = 17.9%**  
deck (16): Ascender's Bane, Bash, Breakthrough, Clumsy, Defend x4, Flash of Steel, Pommel Strike, Strike x5, Unrelenting  
relics: Burning Blood, Neow's Bones, Lead Paperweight, Stone Humidifier

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| event:ROOM_FULL_OF_CHEESE/SEARCH | 17.0% | -0.9 | - | - | yes |

**IRONCLAD A10 act 1 floor 1, relic, hp 64/80, gold 99, run lost; V(now) = 23.9%**  
deck (11): Ascender's Bane, Bash, Defend x4, Strike x5  
relics: Burning Blood

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Precarious Shears | 22.7% | -1.2 | 0.24 | 23.6 |  |
| relic Scroll Boxes | 21.0% | -2.9 | 0.30 | 22.7 |  |
| relic Kaleidoscope | 19.5% | -4.5 | 0.46 | 44.3 | yes |

**IRONCLAD A10 act 1 floor 3, shop, hp 65/80, gold 113, run lost; V(now) = 21.0%**  
deck (13): Ascender's Bane, Bash, Defend x4, Molten Fist, Pommel Strike, Strike x5  
relics: Burning Blood, Lost Coffer

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Kifuda | 29.0% | +8.0 | 0.07 | 33.1 |  |
| Tremble | 22.2% | +1.2 | 0.12 | 17.2 | yes |
| Prowess | 22.2% | +1.2 | 0.14 | 25.8 |  |
| relic Red Skull | 21.5% | +0.5 | 0.03 | 26.0 |  |
| (skip/leave) | 21.0% | +0.0 | 0.08 | 12.0 |  |
| Drum of Battle | 21.0% | -0.0 | 0.06 | 15.8 |  |
| potion Speed Potion | 20.9% | -0.1 | 0.06 | 2.2 |  |
| Pillage | 20.1% | -0.9 | 0.06 | 6.4 |  |
| Vicious | 19.9% | -1.1 | 0.09 | 18.5 | yes |
| Secret Weapon | 19.6% | -1.4 | 0.10 | 2.9 |  |
| potion Dexterity Potion | 19.5% | -1.5 | 0.06 | 6.6 |  |
| Howl from Beyond | 19.4% | -1.6 | 0.07 | 10.5 |  |
| potion Weak Potion | 19.0% | -2.0 | 0.05 | 7.6 |  |
| relic White Beast Statue | 16.2% | -4.8 | 0.01 | 11.8 |  |

**SILENT A10 act 1 floor 4, card_reward, hp 51/70, gold 13, run won; V(now) = 23.5%**  
deck (14): Ascender's Bane, Defend x4, Deflect, Echoing Slash, Mirage, Neutralize, Reflex, Strike x3, Survivor  
relics: Ring of the Snake, New Leaf

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Deflect | 24.0% | +0.4 | 0.26 | 17.4 |  |
| (skip/leave) | 23.5% | +0.0 | 0.38 | 31.0 |  |
| Dagger Spray | 18.4% | -5.2 | 0.18 | 6.9 | yes |
| Poisoned Stab | 18.4% | -5.2 | 0.17 | 4.3 |  |

**SILENT A10 act 2 floor 1, relic, hp 62/75, gold 201, run won; V(now) = 38.4%**  
deck (21): Accuracy+, Ascender's Bane, Backflip, Defend x4, Defend+, Fan of Knives, Hidden Daggers, Leading Strike x2, Neutralize+, Piercing Wail, Snakebite+, Storm of Steel, Strike x3, Strike+, Survivor  
relics: Ring of the Snake, Neow's Bones, New Leaf, Neow's Talisman, Happy Flower, Blood Vial, Vajra

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Alchemical Coffer | 42.2% | +3.8 | 0.34 | 24.6 | yes |
| relic Electric Shrymp | 38.2% | -0.2 | 0.34 | 31.4 |  |
| relic Touch of Orobas | 27.8% | -10.5 | 0.32 | 29.7 |  |

**SILENT A10 act 2 floor 8, shop, hp 20/57, gold 158, run lost; V(now) = 15.8%**  
deck (24): Ascender's Bane, Backflip, Blur, Defend x4, Defend+, Discovery, Flechettes, Footwork, Footwork+, Hidden Daggers x2, Neutralize, Normality, Ricochet, Strike x2, Survivor, Tactician x2, The Bomb+, The Hunt  
relics: Ring of the Snake, Neow's Sacrifice, Fresnel Lens, Sparkling Rouge, Old Coin, Happy Flower, Orrery, Vajra, Philosopher's Stone, Daughter of the Wind

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| potion Block Potion | 18.0% | +2.2 | 0.07 | 15.9 |  |
| potion Distilled Chaos | 17.1% | +1.3 | 0.07 | 9.7 |  |
| (skip/leave) | 15.8% | +0.0 | 0.09 | 12.4 |  |
| Infinite Blades | 15.0% | -0.8 | 0.08 | 24.8 |  |
| Impatience | 14.6% | -1.2 | 0.06 | 7.1 |  |
| Assassinate | 14.5% | -1.3 | 0.12 | 12.0 |  |
| potion Flex Potion | 14.4% | -1.4 | 0.07 | 5.2 |  |
| Expose | 13.9% | -1.9 | 0.15 | 27.0 | yes |
| relic Parrying Shield | 13.8% | -2.0 | 0.05 | 9.0 |  |
| relic Meal Ticket | 13.6% | -2.2 | 0.04 | 8.6 |  |
| relic Sling of Courage | 12.1% | -3.8 | 0.08 | 6.9 |  |
| Splash | 10.9% | -4.9 | 0.04 | 11.5 |  |
| Haze | 10.5% | -5.3 | 0.06 | 9.7 |  |
| Poisoned Stab | 9.4% | -6.5 | 0.02 | 2.5 |  |

**SILENT A10 act 1 floor 4, remove, hp 45/70, gold 363, run lost; V(now) = 17.8%**  
deck (14): Ascender's Bane, Defend x5, Neutralize, Noxious Fumes, Strike x5, Survivor  
relics: Ring of the Snake, Golden Pearl

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| remove Strike | 19.6% | +1.8 | 0.56 | 72.0 | yes |
| remove Ascender's Bane | 19.2% | +1.4 | 0.08 | 0.0 |  |
| remove Defend | 18.4% | +0.6 | 0.22 | 7.8 |  |
| remove Neutralize | 17.4% | -0.4 | 0.05 | 0.1 |  |
| remove Noxious Fumes | 16.9% | -0.9 | 0.05 | 0.8 |  |
| remove Survivor | 13.6% | -4.2 | 0.05 | 0.1 |  |

**SILENT A10 act 1 floor 14, event, hp 40/70, gold 132, run lost; V(now) = 25.4%**  
deck (20): Abrasive+, Ascender's Bane, Cloak and Dagger, Defend x5, Dodge and Roll, Echoing Slash, Leading Strike x2, Neutralize, Predator, Prepared, Strike x4, Survivor  
relics: Ring of the Snake, Hefty Tablet, Sword of Stone, Blood Vial, Toxic Egg, Ice Cream

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| event:DROWNING_BEACON/BOTTLE | 19.2% | -6.2 | - | - | yes |

**DEFECT A10 act 1 floor 9, card_reward, hp 35/75, gold 77, run lost; V(now) = 17.8%**  
deck (16): Ascender's Bane, Ball Lightning, Defend x5, Dualcast, Go for the Eyes, Hologram+, Lightning Rod, Strike x4, Zap  
relics: Cracked Core, Large Capsule, Festive Popper, Data Disk, Permafrost

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Trash to Treasure | 20.8% | +3.1 | 0.54 | 41.0 |  |
| (skip/leave) | 17.8% | -0.0 | 0.25 | 26.5 | yes |
| Barrage | 15.0% | -2.7 | 0.12 | 11.5 |  |
| Hotfix | 12.9% | -4.9 | 0.10 | 6.0 |  |

**DEFECT A10 act 1 floor 1, relic, hp 60/75, gold 99, run lost; V(now) = 13.5%**  
deck (11): Ascender's Bane, Defend x4, Dualcast, Strike x4, Zap  
relics: Cracked Core

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| relic Winged Boots | 17.7% | +4.2 | 0.12 | 14.0 |  |
| relic Silken Tress | 14.6% | +1.1 | 0.66 | 70.1 |  |
| relic Lead Paperweight | 13.6% | +0.0 | 0.22 | 36.8 | yes |

**DEFECT A10 act 1 floor 11, shop, hp 57/75, gold 92, run won; V(now) = 32.4%**  
deck (12): Ascender's Bane, Coolheaded, Defend x4, Dualcast, Strike x2, Sunder+, White Noise+, Zap  
relics: Cracked Core, Precarious Shears, Bellows

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| Boost Away | 34.7% | +2.3 | 0.11 | 26.4 |  |
| potion Fortifier | 34.3% | +1.9 | 0.06 | 6.8 |  |
| Compile Driver | 33.9% | +1.4 | 0.04 | 11.0 | yes |
| Alchemize | 32.8% | +0.4 | 0.08 | 12.5 |  |
| potion Power Potion | 32.7% | +0.3 | 0.07 | 26.5 |  |
| Production | 32.6% | +0.2 | 0.09 | 17.6 |  |
| (skip/leave) | 32.4% | +0.0 | 0.09 | 11.2 |  |
| potion Vulnerable Potion | 31.5% | -0.9 | 0.08 | 4.0 |  |
| Charge Battery | 31.4% | -1.0 | 0.12 | 17.6 |  |
| relic Unsettling Lamp | 31.2% | -1.2 | 0.06 | 4.5 |  |
| relic Parrying Shield | 30.8% | -1.6 | 0.05 | 6.7 |  |
| relic Lava Lamp | 29.5% | -2.9 | 0.03 | 7.6 |  |
| Capacitor | 29.0% | -3.4 | 0.10 | 34.9 |  |
| Gunk Up | 27.4% | -5.1 | 0.03 | 6.8 |  |

**DEFECT A10 act 2 floor 7, remove, hp 12/75, gold 292, run lost; V(now) = 3.9%**  
deck (22): Ascender's Bane, Barrage, Chaos, Curse of the Bell, Defend x4, Defragment, Dualcast, Focused Strike, Hologram+, Leap, Normality, Spoils Map, Strike x2, Subroutine, TURBO, Trash to Treasure, White Noise, Zap  
relics: Cracked Core, Hefty Tablet, Blood Vial, Venerable Tea Set, Calling Bell, Potion Belt, Ornamental Fan, Captain's Wheel, Pendulum

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| remove Normality | 7.6% | +3.8 | 0.39 | 94.8 | yes |
| remove Chaos | 7.0% | +3.1 | 0.09 | 3.6 |  |
| remove Focused Strike | 6.0% | +2.1 | 0.15 | 0.8 |  |
| remove Barrage | 5.0% | +1.2 | 0.06 | 1.0 |  |
| remove Curse of the Bell | 5.0% | +1.1 | 0.02 | 0.3 |  |
| remove Strike | 4.8% | +0.9 | 0.08 | 70.3 |  |
| remove White Noise | 4.8% | +0.9 | 0.01 | 0.3 |  |
| remove Ascender's Bane | 4.4% | +0.6 | 0.02 | 0.0 |  |
| remove Leap | 4.3% | +0.5 | 0.05 | 1.4 |  |
| remove Zap | 4.3% | +0.4 | 0.01 | 3.4 |  |
| remove Defend | 3.9% | +0.1 | 0.02 | 9.8 |  |
| remove TURBO | 3.7% | -0.1 | 0.02 | 0.2 |  |
| remove Dualcast | 3.6% | -0.2 | 0.01 | 0.9 |  |
| remove Subroutine | 3.4% | -0.4 | 0.02 | 0.9 |  |
| remove Trash to Treasure | 3.2% | -0.6 | 0.01 | 0.0 |  |
| remove Hologram+ | 2.5% | -1.4 | 0.01 | 0.2 |  |
| remove Defragment | 2.2% | -1.7 | 0.01 | 0.0 |  |
| remove Spoils Map | 1.0% | -2.9 | 0.01 | 0.1 |  |

**DEFECT A10 act 1 floor 14, event, hp 24/75, gold 224, run lost; V(now) = 27.4%**  
deck (19): Abundance, Ascender's Bane, Beam Cell+, Boost Away, Charge Battery, Claw+, Coolheaded, Defend, Defend+ x3, Dualcast+, Glacier, Strike x4, Trash to Treasure, Zap  
relics: Cracked Core, Dowsing Rod, White Star, Art of War, War Paint

| option | P(win) after | vs now | imitation p | global pick% (A10 wins) | human took |
|---|---|---|---|---|---|
| event:ABYSSAL_BATHS/ABSTAIN | 26.9% | -0.5 | - | - | yes |

## 4.6 changed cards (changed_cards.json: card definition differs between that version and the engine build used for the table)

- v0.113: (none)
- v0.111: Expect a Fight, Forgotten Ritual
- v0.110: Expect a Fight, Forgotten Ritual, Rampage
- v0.109: Expect a Fight, Forgotten Ritual, Rampage, Mangle, Pact's End

rows whose options include a changed card (flag cand_changed): 66798 of 5284931; rows whose deck holds one: 259184. Versions in data: v0.109.0, v0.109.1, v0.110.0, v0.110.1, v0.111.0, v0.113.0
