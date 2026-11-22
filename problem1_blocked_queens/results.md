# Results

planted density=0.25, random density=0.45, seeds=(0, 1, 2), expansion limit=20000

## Performance

| kind | N | seed | solvable | h1 expanded (s) | h2 expanded (s) | h3 expanded (s) | hA expanded (s) |
|---|---|---|---|---|---|---|---|
| planted | 8 | 0 | yes | 29 (0.00) | 13 (0.00) | 30 (0.00) | 11 (0.00) |
| planted | 8 | 1 | yes | 17 (0.00) | 11 (0.00) | 44 (0.00) | 8 (0.00) |
| planted | 8 | 2 | yes | 10 (0.00) | 21 (0.00) | 47 (0.00) | 13 (0.00) |
| planted | 12 | 0 | yes | 113 (0.00) | 38 (0.00) | 1210 (0.03) | 23 (0.00) |
| planted | 12 | 1 | yes | 15 (0.00) | 59 (0.00) | 1330 (0.04) | 15 (0.00) |
| planted | 12 | 2 | yes | 262 (0.00) | 31 (0.00) | 1120 (0.02) | 39 (0.00) |
| planted | 16 | 0 | yes | 172 (0.00) | 130 (0.01) | LIMIT (0.77) | 33 (0.00) |
| planted | 16 | 1 | yes | 56 (0.00) | 94 (0.00) | 16683 (0.60) | 26 (0.00) |
| planted | 16 | 2 | yes | 124 (0.00) | 114 (0.01) | LIMIT (0.76) | 49 (0.00) |
| planted | 20 | 0 | yes | 44 (0.00) | 559 (0.05) | LIMIT (1.55) | 51 (0.00) |
| planted | 20 | 1 | yes | 40 (0.00) | 860 (0.08) | LIMIT (1.56) | 48 (0.00) |
| planted | 20 | 2 | yes | 162 (0.00) | 1430 (0.12) | LIMIT (1.62) | 30 (0.00) |
| planted | 30 | 0 | yes | 30 (0.00) | LIMIT (5.03) | LIMIT (4.86) | 30 (0.01) |
| planted | 30 | 1 | yes | 64 (0.00) | LIMIT (5.72) | LIMIT (5.24) | 35 (0.01) |
| planted | 30 | 2 | yes | 141 (0.00) | LIMIT (5.37) | LIMIT (5.06) | 73 (0.01) |
| planted | 40 | 0 | yes | 89 (0.01) | LIMIT (11.86) | LIMIT (11.31) | 61 (0.01) |
| planted | 40 | 1 | yes | 239 (0.01) | LIMIT (11.05) | LIMIT (10.72) | 46 (0.01) |
| planted | 40 | 2 | yes | 161 (0.01) | LIMIT (10.51) | LIMIT (10.91) | 105 (0.01) |
| planted | 60 | 0 | yes | 170 (0.02) | LIMIT (28.15) | LIMIT (29.05) | 133 (0.04) |
| planted | 60 | 1 | yes | 71 (0.02) | LIMIT (28.00) | LIMIT (26.97) | 110 (0.04) |
| planted | 60 | 2 | yes | 245 (0.02) | LIMIT (26.55) | LIMIT (25.76) | 73 (0.04) |
| random | 8 | 0 | yes | 35 (0.00) | 12 (0.00) | 30 (0.00) | 8 (0.00) |
| random | 8 | 1 | no | 4 (0.00) | 4 (0.00) | 3 (0.00) | 2 (0.00) |
| random | 8 | 2 | yes | 35 (0.00) | 8 (0.00) | 10 (0.00) | 8 (0.00) |
| random | 10 | 0 | yes | 183 (0.00) | 29 (0.00) | 220 (0.00) | 20 (0.00) |
| random | 10 | 1 | yes | 21 (0.00) | 11 (0.00) | 43 (0.00) | 15 (0.00) |
| random | 10 | 2 | yes | 28 (0.00) | 72 (0.00) | 72 (0.00) | 25 (0.00) |
| random | 12 | 0 | yes | 71 (0.00) | 20 (0.00) | 301 (0.01) | 36 (0.00) |
| random | 12 | 1 | yes | 90 (0.00) | 38 (0.00) | 107 (0.00) | 53 (0.00) |
| random | 12 | 2 | yes | 330 (0.00) | 79 (0.00) | 158 (0.00) | 39 (0.00) |
| **total** | | | | **3051** (0.1s), decided 30/30 | **183633** (132.5s), decided 21/30 | **301408** (136.8s), decided 16/30 | **1218** (0.2s), decided 30/30 |

## Admissibility audit

| heuristic | expanded states | of which dead ends | h > h* (overestimates) | admissible on sample |
|---|---|---|---|---|
| H1 remaining queens | 247 | 163 | 0 (0.0%) | yes |
| H2 attacked squares | 252 | 91 | 161 (63.9%) | NO |
| H3 MRV (N / free squares) | 1079 | 337 | 742 (68.8%) | NO |
| HA admissible (dead-end aware) | 134 | 50 | 0 (0.0%) | yes |
