# Problemi 1: Blocked N-Queens me A*

**Problemi** ([ASP Competition](https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml)):
kemi një tabelë N×N dhe N mbretëresha. Disa fusha janë të bllokuara. Duhet të vendosen
N mbretëresha në fusha të pabllokuara, ashtu që asnjë çift të mos jetë në të njëjtin rresht,
kolonë ose diagonale.

Hyrja është në formatin origjinal ASP: `num(1). ... num(N). block(i,j).`. Dalja është
`queen(i,j).`. Shembulli i faqes zgjidhet saktë: `queen(1,3). queen(2,1). queen(3,4). queen(4,2).`

## Si ekzekutohet

```bash
python solve.py instances/example.lp --heuristic all     # të gjitha heuristikat
python solve.py instances/planted_n40.lp                 # heuristika e propozuar hA (default)
python solve.py --random 60 --planted --density 0.3      # instancë e rastit, me zgjidhje të garantuar
python experiments.py                                    # krahasimi + auditi i admisibilitetit -> results.md
python -m unittest -v                                    # testet
```

## Struktura e kodit

| Skedari | Përmbajtja |
|---|---|
| [astar.py](astar.py) | A* gjenerik dhe i ripërdorshëm (nuk di asgjë për mbretëreshat) |
| [blocked_queens.py](blocked_queens.py) | instanca, leximi/shkrimi ASP, formulimi i problemit të kërkimit, kontrolluesi, gjeneratorët |
| [heuristics.py](heuristics.py) | heuristikat H1, H2, H3 dhe heuristika e propozuar admisibile HA |
| [solve.py](solve.py) | CLI për një instancë |
| [experiments.py](experiments.py) | krahasimi i heuristikave dhe auditi empirik i admisibilitetit |

## 1. Formulimi si problem kërkimi

Çdo rresht duhet të ketë saktësisht një mbretëreshë, prandaj ndërtojmë zgjidhjen rresht pas rreshti.

* **Gjendja:** mbretëreshat e vendosura, rreshtat bosh, dhe për çdo rresht bosh një bitmask
  `free[r]` me kolonat ende *legale* (jo të bllokuara dhe jo të sulmuara). Kjo është
  *forward checking*: pas çdo vendosjeje fshihen kolona dhe dy diagonalet në çdo rresht tjetër.
* **Gjendja fillestare:** asnjë mbretëreshë; `free[r]` = fushat e pabllokuara të rreshtit r.
* **Veprimi:** vendos një mbretëreshë në një fushë legale të **rreshtit më të kufizuar**
  (me më pak fusha të lira, parimi *fail-first*, MRV). Kjo nuk humb asnjë zgjidhje, sepse ai
  rresht duhet të marrë mbretëreshë gjithsesi. Faktori i degëzimit bie shumë.
* **Kostoja e hapit:** 1. **Qëllimi:** N mbretëresha të vendosura.

Meqë ofrohen vetëm fusha legale, çdo gjendje e arritshme është pa konflikte. Prandaj
**çdo gjendje qëllim është zgjidhje e vlefshme**, dhe çdo zgjidhje kushton saktësisht N.

### A* (në [astar.py](astar.py))

`f(n) = g(n) + h(n)`. Open list është *min-heap*. Kemi zbulim duplikatesh me `best_g`,
dhe nyjet me `h = ∞` krasiten. Barazimet në f zgjidhen sipas rregullit standard
**më i thellë së pari (g më i madh)**, pastaj me një *tie-breaker* opsional, pastaj FIFO.
Tie-breaking nuk ndikon në optimalitet.

## 2. Tri heuristikat

Le të jenë k mbretëresha të vendosura, R rreshtat bosh (|R| = N − k), dhe `f_r` numri i
fushave legale në rreshtin r. Kostoja e vërtetë deri te qëllimi është:

> h\*(s) = N − k nëse s mund të plotësohet; h\*(s) = ∞ përndryshe.

Të treja heuristikat kanë të njëjtën formë, **h(s) = Σ_{r∈R} φ(f_r)**, dhe ndryshojnë vetëm
te kostoja φ e një rreshti:

| | Emri | φ(f) | Ideja | Admisibile? |
|---|---|---|---|---|
| **H1** | Mbretëreshat e mbetura | 1 | sa hapa mbeten | **Po** (dhe konsistente) |
| **H2** | Fushat e sulmuara | 2 − f/N | penalizon rreshtat që kanë humbur fusha (*least-constraining*) | **Jo**: φ > 1 sapo humbet një fushë |
| **H3** | MRV (N / fusha të lira) | N/f, ∞ kur f = 0 | penalizon fort rreshtat pothuajse të mbyllur dhe zbulon rrugët qorre | **Jo**: φ > 1 kur f < N |

## 3. Rezultatet (nga `experiments.py`, skedari [results.md](results.md))

30 instanca: 21 *planted* (N = 8…60, 25% fusha të bllokuara, me zgjidhje të fshehur që
nuk bllokohet kurrë, pra me zgjidhje të garantuar) dhe 9 të rastit, me 45% fusha të bllokuara.
Kufiri është 20 000 zgjerime.

| Heuristika | Zgjerime gjithsej | Koha | Instanca të vendosura |
|---|---|---|---|
| H1 | 3 051 | 0.1 s | 30/30 |
| H2 | 183 633 | 132.5 s | 21/30 |
| H3 | 301 408 | 136.8 s | 16/30 |
| **HA (e propozuara)** | **1 218** | **0.2 s** | **30/30** |

**Auditi i admisibilitetit.** Për çdo gjendje që A* zgjeroi (N = 6…9), llogaritëm h\*(s)
saktësisht me kërkim shterues dhe numëruam sa herë h(s) > h\*(s):

| Heuristika | Gjendje të zgjeruara | Prej tyre rrugë qorre | Mbivlerësime | Admisibile |
|---|---|---|---|---|
| H1 | 247 | 163 | 0 (0%) | po |
| H2 | 252 | 91 | 161 (63.9%) | **JO** |
| H3 | 1079 | 337 | 742 (68.8%) | **JO** |
| HA | 134 | 50 | 0 (0%) | po |

### Çfarë tregojnë rezultatet

1. **H2 dhe H3 mbivlerësojnë**, dhe kjo i dëmton drejtpërdrejt. Thellë në pemë rreshtat
   humbin fusha, kështu që φ rritet dhe `f = g + h` **rritet me thellësinë**. A* atëherë
   preferon nyjet e cekëta dhe degjeneron në kërkim *breadth-first*: shpërthen për N ≥ 16–30.
2. **H1 është admisibile, por nuk e njeh rrugën qorre.** Te çdo gjendje e gjallë f = N
   (konstante), kështu që A* e drejton vetëm tie-breaking. Megjithatë zgjeron 163 rrugë qorre
   nga 247 gjendje.
3. **Pjesa e vlefshme e H3 është zbulimi i rrugës qorre** (∞ kur një rresht nuk ka më fusha),
   jo vlerësimi numerik që e mbivlerëson.

## 4. Heuristika e propozuar admisibile: HA

Duke u bazuar në pikat 1–3, mbajmë vlerën e saktë të H1 dhe i shtojmë vetëm informacion
që **nuk e mbivlerëson kurrë**:

```
HA(s) = ∞        nëse (a) ndonjë rresht bosh ka f_r = 0
                    ose (b) |∪ kolonat e lira| < N − k                    (pigeonhole / Hall)
                    ose (c) numri i diagonaleve (ose anti-diagonaleve) të lira < N − k
HA(s) = N − k    përndryshe
tie-breaker: H3   (përdoret vetëm për renditjen brenda f të barabartë)
```

**Prova e admisibilitetit.** (a), (b) dhe (c) janë kushte *të nevojshme* që të ekzistojë
një plotësim. Çdo rresht bosh ka nevojë për një fushë, dhe N − k mbretëreshat e mbetura kanë
nevojë për N − k kolona të ndryshme, N − k diagonale të ndryshme dhe N − k anti-diagonale
të ndryshme. Kur një kusht dështon, h\*(s) = ∞, kështu që ∞ nuk është mbivlerësim. Përndryshe
HA = N − k ≤ h\*(s). Pra **HA(s) ≤ h\*(s) për çdo s**.

**Konsistenca:** nëse fëmija s' është i gjallë, HA(s) = N − k = 1 + HA(s'). Nëse s' është
rrugë qorre, HA(s') = ∞. Në të dy rastet HA(s) ≤ c(s,s') + HA(s').

**Dominimi:** HA ≥ H1 kudo, pra HA është **më e informuar** se H1 dhe ende admisibile.

**Pse kjo është forma më e fortë e mundshme.** Meqë h\*(s) ∈ {N − k, ∞}, çdo heuristikë
admisibile duhet të japë ≤ N − k në gjendjet që plotësohen. Pra vlera N − k nuk mund të
përmirësohet, dhe e vetmja mënyrë që një heuristikë admisibile të jetë më e informuar është
**të njohë më shumë rrugë qorre**. HA është e barabartë me h\* kudo, përveç rrugëve qorre që
kushtet (a)–(c) nuk i kapin.

**Pse tie-breaker-i H3 nuk prish asgjë:** ai ndikon vetëm në renditjen e nyjeve me f të
njëjtë, jo në vlerat f. Kështu A* ruan garancinë e optimalitetit, por eksploron si H3:
së pari fëmijët që lënë më shumë liri.

Rezultati: **HA zgjeron 2.5 herë më pak nyje se H1** dhe 150–250 herë më pak se H2/H3.
Zgjidh çdo instancë (N = 60 në 0.04 s) dhe provon mosekzistencën e zgjidhjes kur ajo nuk ekziston.

> Shënim mbi optimalitetin: këtu çdo zgjidhje kushton N, kështu që "optimale" do të thotë
> thjesht "e vlefshme". Rëndësia praktike e admisibilitetit këtu është tjetër: me h ≤ h\*,
> çdo gjendje e gjallë ka f ≤ N dhe f nuk rritet artificialisht me thellësinë, kështu që
> A* vazhdon në thellësi drejt qëllimit. Mbivlerësimi (H2/H3) e prish pikërisht këtë.
