# Problemi 2: Ulja e mysafirëve në tavolina si problem SAT

100 mysafirë, 10 tavolina me nga 10 karrige. Kushtet:

1. çiftet e dhëna **nuk** mund të ulen në të njëjtën tavolinë;
2. çiftet e dhëna **duhet** të ulen në të njëjtën tavolinë;
3. në çdo tavolinë, diferenca midis numrit të meshkujve dhe femrave është **≤ 3**.

## Si ekzekutohet

```bash
python generate.py                                   # krijon instances/*.json
python solve.py instances/planted_hard.json          # zgjidh, verifikon, shtyp uljen
python solve.py instances/planted_hard.json --dimacs formula.cnf   # eksporton formulën CNF
python solve.py instances/unsat.json --no-precheck   # SAT solver-i vetë provon UNSAT
python -m unittest -v
```

| Skedari | Përmbajtja |
|---|---|
| [cnf.py](cnf.py) | ndërtuesi CNF dhe kodimet e kardinalitetit (*exactly-one*, *sequential counter*), eksporti DIMACS |
| [seating.py](seating.py) | instanca (JSON), **kodimi i formulës**, dekodimi, kontrolluesi i pavarur, provat e shpejta të paplotësueshmërisë |
| [solve.py](solve.py) | zgjidhja me CaDiCaL (PySAT) |
| [generate.py](generate.py) | instanca *planted* (me zgjidhje të garantuar) dhe një instancë UNSAT |

Formati i instancës (JSON):
```json
{"tables": 10, "seats": 10, "max_gender_diff": 3,
 "guests": [{"id": "M1", "gender": "M"}, {"id": "M2", "gender": "F"}, ...],
 "conflicts": [["M1", "M5"], ...],
 "together":  [["M2", "M9"], ["M3", "M4", "M7"], ...]}
```
`together` pranon çifte ose **grupe** me çfarëdo madhësie ≥ 2. Një grup [a, b, c] kthehet në
çiftet (a,b), (b,c), sepse "të jenë bashkë" është relacion transitiv.

**Interpretimi i kushtit të gjinisë:** "dallimi ±3" zbatohet **për çdo tavolinë**:
|meshkuj − femra| ≤ 3 në secilën tavolinë. Si pasojë, kushti global (në gjithë ahengun) del
vetvetiu: me 4–6 burra për tavolinë, gjithsej ka 40–60 burra.

## Formula SAT

Bashkësitë: mysafirët G = {1..100}, tavolinat T = {1..10}, S = 10 karrige për tavolinë,
D = 3. Burrat janë M ⊆ G dhe gratë F = G \ M. Çiftet janë C (*conflict*) dhe W (*together*).

**Variablat:** `x(g,t)` është e vërtetë ⇔ mysafiri g ulet në tavolinën t. Kjo jep 100 · 10 = **1000 variabla**.

Formula është **Φ = C1 ∧ C2 ∧ C3 ∧ C4 ∧ C5 (∧ SB)**:

**C1: çdo mysafir ulet në saktësisht një tavolinë**
```
∀g:            ( x(g,1) ∨ x(g,2) ∨ … ∨ x(g,10) )            të paktën një
∀g, ∀t < t':   ( ¬x(g,t) ∨ ¬x(g,t') )                         së shumti një (pairwise)
```

**C2: kapaciteti, çdo tavolinë ka ≤ 10 mysafirë**
```
∀t:   Σ_g x(g,t) ≤ S
```
Meqë 100 = 10 · 10, C1 + C2 sjellin që **çdo tavolinë të jetë saktësisht plot**. Kufiri
"≥ 10" do të ishte i tepërt, ndaj nuk e kodojmë.

**C3: çiftet që nuk mund të jenë bashkë**
```
∀(a,b) ∈ C, ∀t:   ( ¬x(a,t) ∨ ¬x(b,t) )
```

**C4: çiftet që duhet të jenë bashkë**, x(a,t) ↔ x(b,t):
```
∀(a,b) ∈ W, ∀t:   ( ¬x(a,t) ∨ x(b,t) ) ∧ ( x(a,t) ∨ ¬x(b,t) )
```
Transitiviteti (a~b, b~c ⇒ a~c) del vetvetiu nga formula.

**C5: balanca e gjinive, |M_t − F_t| ≤ 3.** Tavolina është plot, pra M_t + F_t = S = 10, dhe:
```
|M_t − F_t| ≤ D  ⇔  |2·M_t − S| ≤ D  ⇔  S − U ≤ M_t ≤ U,   ku U = ⌊(S + D)/2⌋ = 6
```
Pra çdo tavolinë ka **4, 5 ose 6 burra**. Kufiri i poshtëm M_t ≥ 4 është i njëjtë me
F_t ≤ 6, kështu që gjithë kushti bëhet **dy kufizime "së shumti"**:
```
∀t:   Σ_{g∈M} x(g,t) ≤ 6     ∧     Σ_{g∈F} x(g,t) ≤ 6
```

**SB: thyerja e simetrisë (opsionale).** Tavolinat janë të këmbyeshme: çdo zgjidhje ka
10! kopje të barasvlershme. E zgjedhim kopjen ku tavolinat renditen sipas mysafirit më të vogël.
Atëherë mysafiri i i-të (0-based) mund të ulet vetëm në tavolinat 0..i:
```
∀g = i, ∀t > i:   ( ¬x(g,t) )
```
Kjo e ngushton hapësirën e kërkimit pa humbur asnjë zgjidhje deri në riemërtimin e tavolinave.

### Kodimi i kufizimeve "Σ ≤ k" në CNF: *sequential counter* (Sinz, 2005)

Për x₁..xₙ dhe k futen variabla ndihmëse `s(i,j)` = "të paktën j nga x₁..xᵢ janë të vërteta":
```
x_i → s(i,1)                         ( ¬x_i ∨ s(i,1) )
s(i−1,j) → s(i,j)                    ( ¬s(i−1,j) ∨ s(i,j) )
x_i ∧ s(i−1,j−1) → s(i,j)            ( ¬x_i ∨ ¬s(i−1,j−1) ∨ s(i,j) )
x_i ∧ s(i−1,k) → ⊥                   ( ¬x_i ∨ ¬s(i−1,k) )        ndalohet i (k+1)-ti
```
Ky kodim ka O(n·k) klauzola, ndërsa kodimi naiv ka C(n, k+1) klauzola (për n = 100, k = 10
janë rreth 10¹⁴). Përveç kësaj, *unit propagation* mbi të është arc-consistent. Kodimi
testohet me forcë brutale për n ≤ 6 dhe çdo k ([test_seating.py](test_seating.py)).

### Madhësia e formulës (instanca `planted_hard`: 800 konflikte, 60 çifte "bashkë")

| Pjesa | Klauzola |
|---|---|
| C1 saktësisht një tavolinë | 4 600 |
| C2 kapaciteti | 20 600 |
| C3 konfliktet | 8 000 |
| C4 çiftet bashkë | 1 200 |
| C5 balanca e gjinive | 12 520 |
| SB simetria | 45 |
| **Gjithsej** | **46 965 klauzola, 16 780 variabla** (1 000 kryesore + ndihmëse) |

## Rezultatet

| Instanca | Konflikte / bashkë | Rezultati | Koha |
|---|---|---|---|
| planted_easy | 100 / 20 | SAT, verifikuar | 0.04 s |
| planted_medium | 400 / 40 | SAT, verifikuar | 0.04 s |
| planted_hard | 800 / 60 | SAT, verifikuar | 0.17 s |
| unsat (a~b, b~c, por a≠c) | 282 / 29 | UNSAT | 0.03 s |

Çdo model i kthyer nga solver-i dekodohet dhe **kontrollohet në mënyrë të pavarur kundrejt
tekstit të problemit** (`violations()`), jo kundrejt CNF-së. Kështu një gabim eventual
në kodim do të dilte menjëherë në pah.

### Provat e shpejta të paplotësueshmërisë

Para se të thirret solver-i, kontrollohen tri argumente numërimi, që janë prova ekzakte të UNSAT:
* më shumë se 6 · 10 = 60 burra (ose gra) → UNSAT;
* një grup "bashkë" (komponentë *union-find*) me më shumë se 10 anëtarë → UNSAT;
* dy mysafirë në të njëjtin grup "bashkë" që janë edhe në konflikt → UNSAT.

Formula Φ do të ishte UNSAT edhe pa to. Megjithatë, argumentet e numërimit (*pigeonhole*)
janë eksponencialisht të vështira për solver-ët CDCL, që bazohen në rezolucion. P.sh. me
61 burra (pa asnjë konflikt) CaDiCaL **nuk e vendos as pas 180 s** (e matur), ndërsa
kontrolli i numërimit e vendos menjëherë. Me `--no-precheck` vendos vetëm solver-i.
