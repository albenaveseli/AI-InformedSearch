# Problemi 4: SpOC-3 Torso Decompositions me metaheuristika

Burimi: [ESA Optimise, SpOC-3](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About)
dhe [README-ja zyrtare](https://github.com/esa/SpOC3/tree/main/Challenge%201%20Torso%20Decompositions).
Grafet në [data/](data/) janë shkarkuar nga `api.optimize.esa.int/data/spoc3/torso/`.

| Graf | n (kulme) | m (brinjë) | ID i problemit |
|---|---|---|---|
| easy.gr | 1 357 | 2 280 | `small-graph` |
| medium.gr | 1 399 | 13 799 | `medium-graph` |
| hard.gr | 2 426 | 253 895 | `large-graph` |

## Përkufizimi

Vektori i vendimit është **x = [p₁, …, pₙ, t]**, ku p është një permutacion i kulmeve dhe t ∈ {0..n−1}.
* Permutacioni orienton çdo brinjë nga kulmi i hershëm te i vonshmi.
* Duke skanuar p nga e majta në të djathtë, çdo kulm u i bën fqinjët e tij "dalës" (të mëvonshëm,
  përfshirë brinjët e shtuara më parë) çift-për-çift fqinjë. Kjo është **elimination game**.
* **Torso** = n − t kulmet e fundit të p. **Madhësia** = n − t (maksimizohet).
* **Gjerësia** = shkalla dalëse maksimale e një kulmi të torsos në grafin e mbushur (minimizohet).
* Dorëzohen ≤ 20 vektorë. Vlerësimi bëhet me **hypervolume**, dhe gjerësitë > 500 llogariten si 501.

Problemi është **bi-objektiv**: torso e madhe ↔ gjerësi e vogël.

## Si ekzekutohet

```bash
python run.py data/easy.gr --method ne --seconds 120      # ne | sa | hc | greedy
python experiments.py 60 3                                 # 4 metoda x 3 grafe x 3 seeds -> results.md
python merge.py                                            # bashkon të gjitha ekzekutimet -> results/final_*.json
python -m unittest -v
```
Dalja ruhet në `results/<graf>_<metoda>.json`, në formatin e dorëzimit të sfidës:
`[{"decisionVector": [[...], ...], "problem": "small-graph", "challenge": "spoc-3-torso-decompositions"}]`.

| Skedari | Përmbajtja |
|---|---|
| [torso.py](torso.py) | grafi, **vlerësimi i shpejtë ekzakt**, dhe implementimi literal (për teste) |
| [pareto.py](pareto.py) | arkivi Pareto, hypervolume 2D, **zgjedhja optimale e ≤ 20 pikave** (DP) |
| [search.py](search.py) | ndërtimi *min-degree*/GRASP, **4 operatorët** me zgjedhje adaptive, Hill Climbing, Simulated Annealing |
| [neuro.py](neuro.py) | **neuro-evolucioni**: GNN që rendit kulmet, me pesha të evoluuara me Evolution Strategy |
| [run.py](run.py) | CLI dhe shkrimi i dorëzimit |
| [merge.py](merge.py) | bashkon frontet e të gjitha ekzekutimeve, **i rivlerëson** me përkufizimin zyrtar dhe zgjedh 20 pikat optimale |
| [experiments.py](experiments.py) | krahasimi i metodave me të njëjtin buxhet kohe |
| [kaggle_run.py](kaggle_run.py), [kaggle_notebook.ipynb](kaggle_notebook.ipynb) | ekzekutim i gjatë (deri në 11 orë) në Kaggle: një ekzekutim për bërthamë CPU, `merge` periodik |

**Ekzekutimi i gjatë në Kaggle.** Kodi dhe grafet ngarkohen si dataset privat, pastaj notebook-u
nis `python kaggle_run.py --hours 11 --run-minutes 30` në sfond (*Save & Run All*). Skedarët
`results/final_*.json` mbahen gjithmonë të përditësuar, kështu që asgjë nuk humbet edhe nëse
sesioni ndalet më herët. Rezultatet shkarkohen nga skeda *Output*, vendosen në `results/` dhe
bashkohen me `python merge.py`.

## Idetë kryesore të qasjes

### 1. Vlerësim ekzakt dhe shumë i shpejtë
Elimination game naiv kushton O(Σ d²). Ne përdorim dy truke:
* **Tarjan & Yannakakis (1984):** mjafton që bashkësia dalëse e u t'i bashkohet vetëm
  **fqinjit të saj më të hershëm** v. Rezultati është saktësisht grafi i mbushur, sepse kur
  vjen radha e v-së, ai ua përcjell të tjerëve.
* **Bitset-e mbi pozicionet:** bashkësitë dalëse ruhen si `int` të Python-it, ku biti i = pozicioni i.
  "Fqinji më i hershëm" është biti më i ulët (`h & -h`), dhe bashkimi është një `|`.

Llogaritja e shkallëve dalëse kushton **2–6 ms**, edhe për grafin hard me 254 mijë brinjë.
Ndërtimi i bitset-eve nga e para është më i shtrenjtë: në hard 0.1–0.3 s në Python dhe 26 ms
me numpy. Pikërisht për këtë arsye lëvizjet e kërkimit lokal i përditësojnë bitset-et në vend
(seksioni 4), në vend që t'i rindërtojnë. Korrektësia
testohet kundrejt shembullit të README-së zyrtare (madhësia 4, gjerësia 2) dhe kundrejt një
implementimi literal të përkufizimit në 300 grafe të rastit.

### 2. Një vlerësim jep gjithë frontin
Për p fikse, **W(t) = max(outdeg[t..n−1])** nuk rritet kur t rritet. Pra një kalim i vetëm
jep gjerësinë për **çdo** prag t, d.m.th. një front të tërë Pareto për çdo permutacion.
Prandaj t nuk kërkohet fare: kërkojmë vetëm mbi permutacionet, dhe **arkivi** ruan për çdo
gjerësi w t-në më të vogël të arritur dhe permutacionin përkatës.

### 3. Funksioni objektiv i kërkimit
`HV(p) = Σ_t (501 − W_p(t))` është hypervolume-i i të gjitha pikave (t, W_p(t)) të një permutacioni,
me pikën referuese (n, 501). Ky është një skalar i vetëm që i shpërblen përmirësimet në çdo pjesë të frontit.

### 4. Katër operatorë të thjeshtë, nga më i lehti te më i rëndi
Mbahet matrica e fqinjësisë në hapësirën e pozicioneve (`A[i]` = bitset-i i pozicioneve të
fqinjëve të kulmit në pozicionin i). Çdo lëvizje e përditëson atë në vend, pa rindërtim, dhe
ka lëvizjen e kundërt (*undo*):

| # | Operatori | Çfarë bën | Kostoja e përditësimit |
|---|---|---|---|
| 1 | `adjacent_swap` | shkëmben dy kulme fqinje në permutacion, ndryshimi më i vogël i mundshëm | O(deg) |
| 2 | `random_swap` | shkëmben dy kulme të çfarëdoshme | O(deg) |
| 3 | `bottleneck_swap` | zgjedh një t të rastit, merr kulmin b që **përcakton** gjerësinë W(t) dhe e shkëmben me një kulm më të hershëm | O(deg) |
| 4 | `bottleneck_insert` | e njëjta b, por **e fut** më herët. Kulmet ndërmjet zhvendosen një vend, kështu që renditja relative e të gjithë të tjerëve ruhet | O(n): rrotullim i një dritareje bitësh në çdo `A[x]` |

**Zgjedhja adaptive e operatorit** (*probability matching*, `OperatorSelector`). Çdo operator
mban një normë suksesi të zbutur eksponencialisht: `r ← r + α·([HV(p) u rrit] − r)`. Ai zgjidhet
me probabilitet ∝ r + 0.02. Dyshemeja 0.02 garanton që asnjë operator të mos braktiset
përgjithmonë. Kështu kërkimi **mëson vetë** se cili operator punon për cilin graf, pa parametra
të akorduar me dorë.

Matja (SA, 60 s): sa herë secili operator e përmirësoi HV(p).

| Operatori | medium: provat | përmirësime | hard: provat | përmirësime |
|---|---|---|---|---|
| adjacent_swap | 1 574 | 8.6% | 413 | 3.9% |
| random_swap | 1 617 | 9.3% | 872 | 16.4% |
| bottleneck_swap | 1 355 | 8.1% | 1 245 | 25.1% |
| **bottleneck_insert** | **5 082** | **36.1%** | **2 085** | **43.4%** |

Zgjedhësi i jep vetë `bottleneck_insert`-it rreth gjysmën e provave. Ky operator është më i
shtrenjti, por fiton sepse e nxjerr kulmin problematik nga torso pa e prishur pjesën tjetër
të renditjes. Shkëmbimi, përkundrazi, e dërgon një kulm të rastit në fund.

### 5. Metaheuristikat
| Metoda | Përshkrimi |
|---|---|
| **GRASP** (greedy) | eliminimi *minimum-degree* (heuristika klasike e treewidth), pastaj rinisje me *tie-breaking* të rastit |
| **Hill Climbing** | nga zgjidhja më e mirë GRASP, me 4 operatorët adaptivë; pranon vetëm lëvizje që nuk e përkeqësojnë HV-në (lejon lëvizje anësore) |
| **Simulated Annealing** | të njëjtët operatorë, me pranimin Metropolis `P = exp(Δ/T)`. T₀ kalibrohet që një lëvizje mesatare e keqe të pranohet me 5%. Ftohje gjeometrike sipas kohës: `T = T₀ · 10⁻³^(koha/buxheti)` |

Çdo permutacion i vlerësuar i ofrohet arkivit, **edhe kur lëvizja refuzohet**, sepse një
lëvizje mund të jetë më e keqe në total dhe prapë të përmirësojë një pikë të veçantë të frontit.

### 6. Zgjedhja optimale e 20 pikave
Fronti mund të ketë qindra pika, por lejohen vetëm 20. Në 2D, pikat e renditura sipas t kanë
gjerësi zbritëse, dhe kontributi i pikës i para pikës j është drejtkëndëshi
(t_j − t_i)·(501 − w_i). **Programimi dinamik** O(k·m²) gjen nënbashkësinë me hypervolume
**maksimal**. Kjo testohet kundrejt kërkimit shterues të nënbashkësive.

## Rezultatet

Konfigurimi: 60 s për ekzekutim, seeds 0, 1, 2. Ekzekutimet bëhen paralelisht, një bërthamë
CPU për secilin. HV llogaritet mbi ≤ 20 pikat e dorëzuara. "box %" = HV / (n · 501).
Kolonat "w ≤ k" japin torson më të madhe me gjerësi ≤ k (seed-i më i mirë).
Burimi: [results.md](results.md).

| Graf | Metoda | HV mesatar | HV std | HV më i mirë | box % | w ≤ 10 | w ≤ 100 | w ≤ 200 | w ≤ 400 |
|---|---|---|---|---|---|---|---|---|---|
| easy | GRASP | 654 264 | 0 | 654 264 | 96.24% | 11 | 1357 | 1357 | 1357 |
| easy | HC | 652 938 | 3 | 652 941 | 96.04% | 11 | 1357 | 1357 | 1357 |
| easy | SA | 653 528 | 222 | 653 768 | 96.16% | 29 | 1357 | 1357 | 1357 |
| easy | **NE + SA** | **658 601** | 560 | **659 228** | **96.97%** | **355** | 1357 | 1357 | 1357 |
| medium | GRASP | 359 193 | 1 143 | 360 336 | 51.41% | 11 | 101 | 201 | 1399 |
| medium | HC | 358 179 | 3 052 | 360 459 | 51.43% | 11 | 101 | 202 | 1399 |
| medium | SA | 389 768 | 10 697 | 398 796 | 56.90% | 11 | **193** | 447 | 1399 |
| medium | **NE + SA** | **396 439** | **3 945** | **399 142** | **56.95%** | 11 | 143 | **534** | 1399 |
| hard | GRASP | 123 602 | 0 | 123 602 | 10.17% | 11 | 101 | 201 | 401 |
| hard | HC | 369 230 | 56 765 | **434 595** | **35.76%** | 11 | 101 | 203 | **2289** |
| hard | **SA** | **394 005** | 38 523 | 426 975 | 35.13% | 11 | 101 | 202 | 2287 |
| hard | NE + SA | 176 742 | 7 641 | 184 095 | 15.15% | 11 | 107 | 235 | 609 |

**Dorëzimi përfundimtar** (`merge.py`, *portofol*): 36 ekzekutimet e mësipërme plus një SA prej
180 s për çdo graf, të gjitha të rivlerësuara me përkufizimin zyrtar. Për çdo pikë të frontit
fiton metoda që e ka gjetur më të mirën.

| Graf | HV | box % | Disa pika (madhësia e torsos, gjerësia) |
|---|---|---|---|
| easy | 660 167 | **97.10%** | (1357, 19), (411, 18), (355, 10), (297, 6), (251, 1), (1, 0) |
| medium | 418 290 | **59.68%** | (1399, 268), (673, 257), (548, 198), (443, 117), (166, 86), (21, 14) |
| hard | 738 819 | **60.79%** | të 20 pikat janë në [results/final_hard.json](results/final_hard.json) |

Rritja totale prej versionit të parë (vetëm shkëmbime): easy 96.62% → 97.10%, medium
52.85% → 59.68%, hard 39.25% → 60.79%.

### Efekti i operatorëve të rinj
Versioni i parë përdorte vetëm dy lëvizje (50% `random_swap`, 50% `bottleneck_swap`). Të dy
versionet u ekzekutuan **njëkohësisht** në të njëjtin kompjuter (seed 1, 60 s), që krahasimi
të jetë i drejtë:

| Graf | HC i vjetër | HC i ri | SA i vjetër | SA i ri |
|---|---|---|---|---|
| easy | 652 932 | 652 935 | 654 648 | 654 514 |
| medium | 354 794 | 354 765 | 355 374 | **397 772** (+12%) |
| hard | 364 172 | **423 982** (+16%) | 127 461 | **504 177** (×4) |


### Analiza
* **GRASP / min-degree** jep një gjerësi të mirë për grafin e plotë (19 në easy, 268 në medium),
  por fronti i tij është "i sheshtë". Gjerësia mbetet e lartë deri në torso shumë të vogla, sepse
  min-degree i lë kulmet e bërthamës së dendur për në fund.
* **Hill Climbing** ngec shpejt në easy dhe medium. HV(p) është shuma mbi të gjitha t-të, ndaj
  pothuajse çdo lëvizje përkeqëson diçka dhe HC mbetet në optimumin lokal të GRASP-it. Në
  **hard** fronti fillestar është shumë larg optimumit dhe HC e rrit HV-në **4×**: torso me
  2300 kulme në vend të 401 për gjerësi ≤ 400.
* **Simulated Annealing** është metoda më e mirë në hard. Pranimi i lëvizjeve të këqija e
  nxjerr nga pllajat, dhe në medium e çon torson me gjerësi ≤ 200 nga 201 në 447 kulme.
* **Neuro-evolucioni (NE + SA)** është metoda më e mirë në **easy** dhe **medium**. Në easy
  gjen një torso me **355 kulme dhe gjerësi ≤ 10**, kurse SA gjen 29 dhe GRASP 11. Rrjeti mëson
  një renditje *globale* që asnjë lëvizje lokale nuk e arrin nga min-degree. Në medium ka
  mesataren më të lartë dhe variancën 3× më të vogël se SA.
* **NE dështon në hard**, dhe arsyeja u mat. Me 60 s ka kohë vetëm për ~15 gjenerata. Për më
  tepër, renditja që prodhon rrjeti është optimum lokal i thellë për operatorët tanë: SA i
  nisur prej saj mbeti në HV(p) = 169 925 për 2 298 vlerësime, ndërsa SA i nisur nga GRASP
  arriti 408 026. Prandaj dorëzimi përfundimtar është një **portofol**, ku `merge.py` merr për
  çdo pikë metodën më të mirë.
* **Kalibrimi i T₀** u zgjodh eksperimentalisht. Me një pranim fillestar 30% për lëvizjen
  mesatare të keqe, SA ishte shumë "i nxehtë" në hard (HV ≈ 142k), ndërsa me 5% doli HV ≈ 410k
  (seed 0, 60 s, me operatorët e vjetër).
* **Koha është faktori kryesor për grafin hard:** SA me 180 s arrin 60.8%, kurse me 60 s 35–44%.
  Ka vetëm ~100–250 vlerësime/s, sepse çdo vlerësim kalon nëpër 254 mijë brinjë.

## Ideja e profesorit: hill climbing me operatorë + neuro-evolucion
Sugjerimi i profesorit kishte dy pjesë, dhe **të dyja u implementuan**.
1. *"Filloni me 3–4 operatorë të thjeshtë dhe me kodin e vlerësimit, pastaj kaloni te më të
   rëndët."* Kjo është përshkruar në seksionin 4. Rendi ynë ishte pikërisht ky:
   * vlerësimi i shpejtë ekzakt;
   * shkëmbimet O(deg);
   * operatori më i rëndë O(n), `bottleneck_insert`, i cili doli më i miri;
   * në fund, zgjedhja adaptive mes tyre.
2. *Rrjet neural me pesha mbi nyjet dhe lidhjet e brinjëve, i evoluuar (neuro-evolucion).*
   Kjo është përshkruar në seksionin 7, [neuro.py](neuro.py).

### 7. Neuro-evolucion: një GNN që i rendit kulmet ([neuro.py](neuro.py))
**Rrjeti.** Një *graph neural network* me dy shtresa *message passing*. Çdo kulm lexon tiparet
e veta dhe mesataren e tipareve të fqinjëve, pra informacioni rrjedh **përgjatë brinjëve**:
```
H1    = tanh(X  W1 + Â X  U1 + b1)        Â = matrica e fqinjësisë e normalizuar sipas rreshtit
H2    = tanh(H1 W2 + Â H1 U2 + b2)
score = rang_min-degree + H2 w            p = kulmet të renditura sipas score
```
Tiparet X (6 për kulm, të standardizuara) janë:
* shkalla (log);
* numri *k-core*;
* shkalla mesatare e fqinjëve;
* koeficienti i *clustering*;
* rangu në renditjen *min-degree*;
* shkalla e eliminimit në atë renditje.

Gjithsej rrjeti ka **248 pesha**.

**Evolucioni.** HV(p) nuk është i diferencueshëm, ndaj peshat nuk trajnohen me gradient. Ato
**evoluohen** me *OpenAI Evolution Strategy* (Salimans et al., 2017). Në çdo gjeneratë:
* zgjidhen 8 drejtime të rastit ε, dhe vlerësohen θ ± σε (*antithetic sampling*);
* fitnesi zëvendësohet me rangun (*centred ranks*), që e bën metodën të pandjeshme ndaj shkallës së HV-së;
* θ lëviz në drejtimin mesatar të peshuar me rangje.

Fitnesi është HV(p), i njëjti objektiv si në kërkimin lokal, dhe çdo permutacion i prodhuar
shkon në arkivin Pareto.

**Pse fillon nga min-degree.** Me θ = 0 pjesa e mësuar zhduket dhe `score = rangu min-degree`.
Pra evolucioni **nis saktësisht nga zgjidhja GRASP** dhe ruan vetëm atë që e përmirëson. Kjo
testohet në `test_zero_weights_reproduce_min_degree`.

**Shpejtësia.** Çdo fitnes kërkon një vlerësim nga e para. Për grafin hard, ndërtimi i bitset-eve
bëhet me numpy: permutohet një matricë booleane dhe çdo rresht paketohet në një `int`. Kjo e
ul kohën nga 128 ms në 26 ms. Metoda `ne` në `run.py` përdor 50% të kohës për neuro-evolucion
dhe pjesën tjetër për SA, duke nisur nga permutacioni më i mirë i rrjetit.

**Akordimi i ES-së (30 s, HV(p)).** σ = 0.02 doli vlera e vetme e qëndrueshme në easy dhe medium.
U provuan edhe dy alternativa:
* (1+λ)-ES elitiste me rregullin 1/5: rreth 1.7× më e mirë në hard, por **ngec plotësisht** në
  easy dhe medium, sepse lëvizjet larg optimumit lokal të min-degree refuzohen gjithmonë;
* OpenAI-ES me σ adaptiv: σ zvogëlohet deri në minimum dhe easy ngec.

OpenAI-ES fiton në easy dhe medium sepse qendra θ **lëviz edhe kur gjenerata nuk përmirëson**,
dhe kështu del nga optimumi lokal.

## Ide të provuara dhe të refuzuara
* **Shkallëzimi fiks i operatorëve** (VND): përdor operatorin më të lehtë derisa të mos
  përmirësojë më për 100 prova, pastaj kalo te tjetri; çdo përmirësim të kthen te i pari. Kjo
  e rrëzoi HC-në në hard nga 448 768 në 161 998. `adjacent_swap` përmirëson rrallë (~0.6%),
  por mjaftueshëm sa të rikthejë gjithmonë kërkimin te vetja, kështu që operatorët e fortë
  pothuajse nuk provoheshin. Zgjedhja adaptive e zgjidh këtë vetvetiu.
* **Një term ndihmës për fill-in** (`HV − λ·Σ outdeg`), për t'i dhënë kërkimit gradient në
  pllajat e HV-së, e përkeqësoi SA-në (HV 655 427 → 652 936 në easy). Termi i mbushjes e
  dominonte sinjalin e HV-së, ndaj u hoq.

## Supozimet
* README-ja zyrtare nuk e publikon pikën referuese të hypervolume-it. Ne përdorim (t, w) = (n, 501),
  në përputhje me rregullin "gjerësia > 500 llogaritet si 501".
