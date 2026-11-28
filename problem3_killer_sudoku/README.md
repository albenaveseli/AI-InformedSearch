# Problemi 3: Killer Sudoku me Constraint Programming (CSP)

**Rregullat** ([sudoku.com/killer](https://sudoku.com/killer)): rrjetë 9×9 me shifra 1–9.
Çdo rresht, kolonë dhe kuti 3×3 përmban secilën shifër saktësisht një herë. Rrjeta është
e ndarë në **kafaze** (*cages*). Shifrat e një kafazi kanë shumën e dhënë dhe **nuk përsëriten**
brenda kafazit. Nuk ka shifra të dhëna paraprakisht.

## Si ekzekutohet

```bash
python solve.py instances/killer_hard.json            # zgjidh me solver-in tonë CSP
python solve.py instances/killer_hard.json --check    # + verifikim me Google OR-Tools CP-SAT
python generate.py                                    # gjeneron enigma të reja me zgjidhje unike
python -m unittest -v
```

**Enigmat nga sudoku.com:** faqja i vizaton enigmat me JavaScript, dhe HTML-ja nuk përmban të
dhënat e kafazeve. Prandaj ato nuk mund të shkarkohen automatikisht (u kontrollua). Enigmat në
[instances/](instances/) janë gjeneruar nga ne, me të njëjtat rregulla dhe me zgjidhje unike të
provuar. Një enigmë konkrete nga sudoku.com zgjidhet duke shkruar kafazet e saj në JSON
(rresht, kolonë 1-based):
```json
{"name": "sudoku.com expert", "cages": [{"sum": 15, "cells": [[1,1],[1,2],[2,1]]}, ...]}
```
Modeli kontrollon që kafazet të mos mbivendosen, që shumat të jenë të mundshme dhe që
mbulimi i plotë të japë shumën 405.

| Skedari | Përmbajtja |
|---|---|
| [csp.py](csp.py) | **solver gjenerik CSP**: domene si bitmask, AC-3 (radhë propagimi), backtracking + MRV + MAC |
| [constraints.py](constraints.py) | kufizimet `AllDifferent` dhe `CageSum` (me GAC të plotë) |
| [killer.py](killer.py) | modeli Killer Sudoku: I/O, ndërtimi i CSP-së, kontrolluesi, vizatimi |
| [generate.py](generate.py) | gjeneratori i enigmave me **zgjidhje unike** |
| [cpsat_check.py](cpsat_check.py) | i njëjti model në OR-Tools CP-SAT, si kontroll i pavarur |

## Modeli CSP

| | |
|---|---|
| **Variablat** | X_rc për 81 qelizat |
| **Domenet** | {1, …, 9} (bitmask 9-bitësh) |
| **C_row** | AllDifferent(X_r1..X_r9), r = 1..9 |
| **C_col** | AllDifferent(X_1c..X_9c), c = 1..9 |
| **C_box** | AllDifferent mbi secilën kuti 3×3 |
| **C_cage** | për çdo kafaz K me shumë s: AllDifferent(K) ∧ Σ_{i∈K} X_i = s, si **një kufizim i vetëm** |

## Teknikat e CSP-së

**1. Propagimi i kufizimeve (AC-3).** Sa herë që ngushtohet domeni i një variable, futen
në radhë të gjitha kufizimet që e përmbajnë atë. Procesi vazhdon deri në pikën fikse.

**2. AllDifferent për rreshta, kolona dhe kuti:**
* *eliminimi i singleton-it*: një vlerë e caktuar hiqet nga qelizat e tjera;
* *pigeonhole*: nëse bashkimi i domeneve ka më pak vlera se qeliza → dështim;
* *hidden single*: në një shtëpi me 9 qeliza ku çdo shifër **duhet** të shfaqet, nëse një
  shifër është e mundshme vetëm në një qelizë, ajo vendoset aty.

**3. CageSum me Generalized Arc Consistency (GAC).** Një shifër mbetet në domenin e një
qelize **vetëm nëse** ekziston të paktën një plotësim i tërë i kafazit me shifra të ndryshme,
brenda domeneve aktuale dhe me shumën ekzakte. Kjo realizohet me programim dinamik mbi
gjendjet *(qeliza i, bashkësia e shifrave të përdorura)*:
* kalimi përpara: cilat bashkësi shifrash janë të arritshme pas qelizave 0..i−1;
* kalimi prapa: cilat prej tyre plotësohen deri te shuma ekzakte.

Meqë ka ≤ 2⁹ = 512 bashkësi për shtresë, kjo është e lirë dhe **ekzakte**. Kombinimi i
"të ndryshme + shuma" në një kufizim është shumë më i fortë sesa dy kufizime të veçanta.
P.sh. kafazi me 2 qeliza dhe shumë 3 detyron menjëherë {1,2}, dhe ai me 3 qeliza dhe shumë 24
detyron {7,8,9}. Propagatori testohet kundrejt forcës brutale në 400 raste të rastit.

**4. Kërkimi: backtracking + MRV + MAC.** Zgjidhet variabla me domenin më të vogël
(*Minimum Remaining Values*, "fail-first"), dhe pas çdo vendimi bëhet propagim i plotë
(*Maintaining Arc Consistency*). Solver-i kërkon deri në **2 zgjidhje**, kështu që njëkohësisht
**provon unicitetin**.

## Gjeneratori i enigmave me zgjidhje unike

1. Rrjetë e plotë e rastit: zgjidhet Sudoku bosh me renditje të rastit të vlerave.
2. Ndarje e rastit në kafaze të lidhura, pa shifra të përsëritura. Kafazet me 1 qelizë
   bashkohen me fqinjët, sepse ato janë thjesht shifra të dhëna.
3. **Riparimi i unicitetit:** sa kohë solver-i gjen 2 zgjidhje, ndahet kafazi që përmban
   një qelizë ku ato ndryshojnë. Procesi përfundon gjithmonë, sepse kafazet bëhen gjithnjë
   më të vegjël.

## Rezultatet

| Enigma | Kafaze | Nyje kërkimi | Backtrack | Koha | Unike | OR-Tools pajtohet |
|---|---|---|---|---|---|---|
| killer_easy | 33 (2–5 qeliza) | 4 | 6 | 0.06 s | po | po |
| killer_medium | 31 (1–6 qeliza) | 20 | 38 | 0.09 s | po | po |
| killer_hard | 26 (1–7 qeliza) | 33 | 74 | 0.22 s | po | po |

Çdo zgjidhje kontrollohet nga `is_valid_solution()` drejtpërdrejt kundrejt rregullave të lojës,
dhe krahasohet me zgjidhjen e OR-Tools CP-SAT, një solver CP profesional me model të pavarur.
