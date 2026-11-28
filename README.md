# Detyra 2: AI (Kërkimi i informuar, CSP, SAT, Metaheuristikat)

Çdo problem është në dosjen e vet, i pavarur nga të tjerët, me README-në e vet. Atje
shpjegohen qasja, formulat, prova e korrektësisë dhe rezultatet.

| # | Problemi | Qasja | Dosja |
|---|---|---|---|
| 1 | Blocked N-Queens | **A\*** me 3 heuristika + heuristika e propozuar **admisibile** HA, me provë dhe audit empirik | [problem1_blocked_queens/](problem1_blocked_queens/) |
| 2 | Ulja e 100 mysafirëve në 10 tavolina | **Formula SAT** (CNF, *sequential counter*), zgjidhur me CaDiCaL | [problem2_sat_seating/](problem2_sat_seating/) |
| 3 | Killer Sudoku | **CSP**: solver i yni (AC-3, GAC për kafazet, MRV, MAC) + kontroll me OR-Tools | [problem3_killer_sudoku/](problem3_killer_sudoku/) |
| 4 | SpOC-3 Torso Decompositions | **Metaheuristika**: GRASP, Hill Climbing, **Simulated Annealing** me 4 operatorë adaptivë dhe **neuro-evolucion** (GNN + Evolution Strategy), me arkiv Pareto | [problem4_torso/](problem4_torso/) |

## Instalimi

Python ≥ 3.10 (u testua me 3.14).

```bash
pip install -r requirements.txt
```

## Ekzekutimi i shpejtë

```bash
cd problem1_blocked_queens && python solve.py instances/example.lp --heuristic all
cd problem2_sat_seating    && python solve.py instances/planted_hard.json
cd problem3_killer_sudoku  && python solve.py instances/killer_hard.json --check
cd problem4_torso          && python run.py data/easy.gr --method sa --seconds 60
```

Testet: `python -m unittest -v` brenda secilës dosje (32 teste gjithsej).

## Parimet e përbashkëta

* **Algoritmi ndahet nga problemi.** A\* ([astar.py](problem1_blocked_queens/astar.py)),
  solver-i CSP ([csp.py](problem3_killer_sudoku/csp.py)) dhe ndërtuesi CNF
  ([cnf.py](problem2_sat_seating/cnf.py)) janë gjenerikë dhe të ripërdorshëm.
* **Çdo rezultat verifikohet në mënyrë të pavarur.** Kontrolluesit e zgjidhjes ndjekin tekstin
  e problemit, jo modelin: `is_valid_solution` (1, 3), `violations` (2), dhe për problemin 4
  `evaluate` krahasuar me një implementim literal të përkufizimit.
* **Instancat kanë zgjidhje të garantuar** (*planted*) kur duhet matur performanca, dhe ka
  instanca pa zgjidhje për të testuar zbulimin e mosekzistencës.
* **Eksperimentet riprodhohen**: të gjitha përdorin *seed* fiks.
