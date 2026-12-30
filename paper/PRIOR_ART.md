# Prior Art, Overlap Analysis, and Literature Scope

This document records the prior art relevant to both the **modular irregularity strength** `ms(C_m □ H)` and the **ordinary irregularity strength** `s(C_m □ H)` of Cartesian products of cycles with regular matched graphs, including definite ordinary overlaps, unresolved literature dependencies, and search limits.

---

## 1. Summary of Priority Position

| Invariant | Status | Notes |
|---|---|---|
| **Modular irregularity strength** `ms(C_m □ H)` | **No prior determination located** | Established here as `ms(C_m □ H) = 1 + ceil((N - 1)/5)` for cubic `H` with a perfect matching (`m >= 4`, `4 | N`), via consecutive vertex sums and Bača et al. (2020, Lemma 2.2). Follows automatically from any optimal ordinary labeling only when `N === 16 (mod 20)` (`4 | N` and `N === 1 mod 5`); for other `N`, ordinary results do not automatically settle `ms`. |
| **Ordinary irregularity strength** `s(C_m □ H)` | **No priority claim made** | Definite ordinary anticipations exist (`Q_5`, higher hypercubes `Q_n`, toroidal grids `C_m □ C_n`). Moreover, every `C_m □ H` is a compound graph in the sense of Togni (2000, Zbl `0944.05088`), whose full text has not been read. |

---

## 2. Modular Irregularity Strength Literature

### 2.1 Origin, Consecutive-Sum Lemma, and Parity Obstruction

- **Origin:** Gallian's *Dynamic Survey of Graph Labeling* (29th edition, 6 November 2026) credits K. Muthugurupackiam and S. Ramya (2018) with introducing modular irregular labelings.
- **Bača, Muthugurupackiam, Kathiresan, and Ramya (2020):** *"Modular irregularity strength of graphs"*, *Electronic Journal of Graph Theory and Applications (EJGTA)* 8(2) (2020), 435-443, DOI [`10.5614/ejgta.2020.8.2.19`](https://doi.org/10.5614/ejgta.2020.8.2.19) ([PDF](https://www.ejgta.org/index.php/ejgta/article/download/254/pdf_152)).
  - **Lemma 2.2:** If an optimal edge labeling produces consecutive vertex sums, then `ms(G) = s(G)`. Our modular result is a direct application of Lemma 2.2 to our explicit consecutive-sum construction.
  - **Parity obstruction (Theorem 2.2):** Whenever `|V(G)| === 2 (mod 4)`, `ms(G) = infinity`.
  - **Cycle formula (Theorem 2.6):** Determines `ms(C_n)`, providing the `C_8` (`ms = 5`) positive and negative controls in our verification suite.
  - **No `ms = s` conjecture:** Bača et al. (2020) **never conjectured** that `ms(G) = s(G)` whenever `|V(G)| != 2 (mod 4)`. On the contrary, they explicitly refuted equality using the star `K_{1,3}` (of order `4`, divisible by `4`), showing `s(K_{1,3}) = 3 < 4 = ms(K_{1,3})`, and posed **Problem 2**: *"Characterize the graph for which modular irregularity strength is strictly greater than the irregularity strength."* Accordingly, our theorem is presented strictly as an infinite 5-regular family with `ms(G) = s(G)`, not as evidence for any non-existent general equality conjecture.

### 2.2 How Independent Is `ms` from `s`?

Because `ms(C_m □ H)` follows from consecutive sums via Lemma 2.2, the modular result is a corollary of the consecutive-sum construction rather than an independent invariant computation. Note a subtle interaction with potential ordinary overlaps: when `d = 5` and `N === 1 (mod 5)`, there are exactly `N` possible sums in `[5, 5(K + 1)]`, so **every** optimal ordinary labeling is automatically consecutive. Combined with `4 | N`, this occurs whenever `N === 16 (mod 20)`. For all other residue classes `N === 0, 4, 8, 12 (mod 20)`, optimal ordinary labelings need not be consecutive, so prior ordinary values (including `s(Q_5) = 8`, where `N = 32 === 12 mod 20`) do not by themselves settle `ms`.

### 2.3 Prior Modular Families and Corona-Product Papers

Known `ms` families located in the literature include paths, cycles, stars, triangular graphs, gears, fans, wheels, friendship graphs, double stars, tadpole and double-cycle graphs, triangular and generalized books, flower-type graphs, complete and near-balanced complete bipartite graphs (Suparta et al., *EJGTA*, 2024, [PDF](https://ejgta.org/index.php/ejgta/article/viewFile/1348/pdf_297)), disjoint cycle unions, middle graphs, sunlet, cycle barbell and `m`-Harary cycle graphs, ladder-type graphs, vertex amalgamations, comb products, and corona products. No prior determination of `ms` was located for `C_m □ H`, `C_m □ GP(a, b)`, `C_m □ C_n`, hypercubes, or any 5-regular Cartesian product family.

The closest modular papers in terms of hypotheses concern the **corona product** (a distinct graph operation from the Cartesian product):
- **Ariyanti, Barack, John, and Bustamam (2026):** *Journal of the Indonesian Mathematical Society (JIMS)* 32(1) (2026), DOI [`10.22342/jims.v32i1.2248`](https://doi.org/10.22342/jims.v32i1.2248). Notably, this paper also assumes a regular graph with a perfect matching, applied to the corona product rather than the Cartesian product.
- **Barack et al. (2024):** *Discrete Mathematics Letters (DML)* 13 (2024), DOI [`10.47443/dml.2024.041`](https://doi.org/10.47443/dml.2024.041), studying the modular irregularity strength of corona products.

### 2.4 Generic Modular Comparator

For any connected graph of order `N` divisible by `4`, **Anholcer, Cichacz, and Milanič (2012)** ([`arXiv:1205.2569`](https://arxiv.org/abs/1205.2569), Theorem 1.1) provides an irregular labeling in the cyclic group `Z_N` (group irregularity strength, a distinct invariant minimizing group order). Representing `0 in Z_N` by `N` and nonzero elements by `{1, ..., N - 1}` yields the generic derived upper bound `ms(G) <= N`.

---

## 3. Ordinary Irregularity Strength: Unresolved and Definite Overlaps

### 3.1 Togni (2000) Compound Graphs (Unread Full Text)

- **Citation:** O. Togni, *"Irregularity strength and compound graphs"*, *Discrete Mathematics* 218 (2000), 235-243, DOI [`10.1016/S0012-365X(99)00305-2`](https://doi.org/10.1016/S0012-365X(99)00305-2); zbMATH review [Zbl `0944.05088`](https://zbmath.org/1453331); HAL record [`hal-00802760v1`](https://ube.hal.science/hal-00802760v1).
- **Exact definition from Zbl `0944.05088`:**
  > *"A compound graph of two graphs H and G is obtained by replacing each vertex of H by a copy of G and adding some perfect matching between any two copies which were linked in H. An upper bound is derived for the irregularity strength of a compound graph, leading to determination of the exact irregularity strength for two particular families of graphs."*
- **Structural overlap:** Taking the outer graph to be `C_m`, the inner graph to be our cubic (or `r`-regular) graph `H`, and every matching between adjacent copies to be the identity matching yields **precisely** the Cartesian product `C_m □ H`. Thus **every graph in our theorem is a compound graph in Togni's (2000) sense** (and the HAL abstract notes that Togni's general bound applies to regular compound graphs).
- **Access disclosure:** Automated retrieval of the full text on ScienceDirect encountered an HTTP 403 anti-bot challenge, which was not bypassed. Crossref indicates an Elsevier open-archive license (from 17 July 2013), so a human reader may be able to consult it directly in a standard browser; Togni's 1998 Bordeaux thesis (*"Force des graphes. Indice optique des reseaux"*) is a second potential source. Until Togni (2000) is read in full text to verify its general compound-graph bound, its two exact families, and whether its sums are consecutive, **zero priority claim is made for ordinary `s(C_m □ H)`**, and implicit modular consequences via consecutive sums (or at `N === 16 mod 20`) cannot be ruled out.

### 3.2 Definite Anticipations of Ordinary Values

1. **Hypercubes `Q_n` (Ebert et al. 1990 / OEIS `A373895`):**
   - Ebert, Hemminger, et al. (*Congr. Numer.* 71, 1990, 39-52), as indexed by [OEIS `A373895`](https://oeis.org/A373895), established `s(Q_n) = ceil((2^n + n - 1) / n)`.
   - Because `Q_5 = C_4 □ Q_3 = C_4 □ GP(4, 1)` (`N = 32`, `d = 5`), the ordinary value **`s(Q_5) = 8` lies directly inside our headline cubic family** and was already known.
   - More generally, `Q_n = C_4 □ Q_{n-2}` overlaps the ordinary part of our general `r`-regular theorem for `n >= 4` (including `Q_4 = C_4 □ C_4`, `s = 5`; `Q_5`, `s = 8`; `Q_6`, `s = 12`).
2. **Toroidal Grids `C_m □ C_n` (Togni 1997):**
   - O. Togni, *"Irregularity strength of the toroidal grid"*, *Discrete Mathematics* 165-166 (1997), 609-620 ([ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0012365X96002075)), proved `s(C_m □ C_n) = ceil((mn + 3) / 4)`.
   - This anticipates the ordinary value of **all** toroidal grids covered by the `r = 2` (`d = 4`) case of our general theorem, not only `Q_4 = C_4 □ C_4`.
3. **Infinite Regular Families Meeting the Counting Bound:**
   - Faudree, Jacobson, Lehel, and Schelp (1989) already showed that infinitely many `r`-regular graphs attain the counting lower bound `(N + r - 1) / r`. Meeting the counting bound on an infinite regular family is therefore not novel in itself.

### 3.3 Faudree-Lehel Conjecture, Deng (December 2026), and Generic Bounds

- **Deng (December 2026, unrefereed preprint):** K. Deng, *"A proof of the Faudree-Lehel conjecture"*, [`arXiv:2612.38543`](https://arxiv.org/abs/2612.38543) (v1: 23 December 2026; v2: 28 December 2026). This unrefereed preprint claims `s(G) <= n / delta + C` with an unspecified absolute constant `C`, and gives exact values in Section 10 for certain bipartite-like graphs, joins with regular graphs, and disjoint triangles (none covering `C_m □ H`). Because Deng's preprint has no explicit numerical constant `C`, our contribution on this family is strictly **exactness** (and specifically **exact modular irregularity strength `ms`**). For ordinary irregularity strength, our family also satisfies Deng's Conjecture 11 (`s(G) <= ceil(n / delta) + 1` outside a small exceptional family).
- **Foundational generic upper bounds:**
  - Faudree and Lehel (1987/1988): `ceil(N / 2) + 9` for regular graphs (summarized in Bača et al. 2020, p. 436).
  - Kalkowski, Karoński, and Pfender (2011), *SIAM J. Discrete Math.* 25(3), 1319-1321, DOI [`10.1137/090774112`](https://epubs.siam.org/doi/10.1137/090774112): `6 * ceil(N / d)` for regular graphs.
  - Majerski and Przybyło (2014), *SIAM J. Discrete Math.* 28(1), 549-564, DOI [`10.1137/120886650`](https://epubs.siam.org/doi/10.1137/120886650), and Przybyło (2021 [`arXiv:2109.04317`](https://arxiv.org/abs/2109.04317); 2024 [`arXiv:2406.09584`](https://arxiv.org/abs/2406.09584)): dense and asymptotic Faudree-Lehel bounds.
  - MathWorld, [*Irregularity Strength*](https://mathworld.wolfram.com/IrregularityStrength.html): weighted-degree conventions, counting lower bound, Nierhoff bound, and summary of general bounds.
- **Qualified `C_100 □ Petersen` comparison:** On `C_100 □ GP(5, 2)` (`N = 1000`, `d = 5`), our exact value is `ms = s = 201`. Compared against the explicit generic bounds `N / 2 + 9 = 509` (ordinary) and `N = 1000` (derived modular bound from Anholcer, Cichacz, and Milanič Theorem 1.1), `201` is strictly smaller. **Qualification:** `509` and `1000` are generic graph bounds only; for ordinary `s`, the directly relevant comparator is Togni's (2000) compound-graph bound, which remains unread.

---

## 4. Gallian's Dynamic Survey and Related Excluded Variants

- **Gallian's Dynamic Survey (29th edition, 6 November 2026):** J. A. Gallian, *"A Dynamic Survey of Graph Labeling"*, *Electronic Journal of Combinatorics*, DS6, 29th edition (6 November 2026), [article page](https://www.combinatorics.org/ojs/index.php/eljc/article/view/DS6). Searching the 29th edition reveals no ordinary or modular irregularity strength result for `C_m □ H`. **Important limitation:** Gallian's 29th edition omits both Togni (1997) and Togni (2000) from its irregularity strength section, so its silence is weak negative evidence.
- **Related invariants excluded from claims:**
  - *Total edge/vertex irregularity strength (`tes`, `tvs`):* Bača, Jendroľ, Miller, and Ryan (2007, *Discrete Math.* 307, 1378-1388); Shan and Zhong (2026, [`arXiv:2609.30114`](https://arxiv.org/abs/2609.30114)); Barra, Saputro, and Tanaka (2026, [`arXiv:2611.16338`](https://arxiv.org/abs/2611.16338)). No `tes` or `tvs` claim is made here.
  - *Factor graphs alone and non-product families:* Jendroľ and Žoldák (1995, *Math. Slovaca* 45, 113-118) for `s(GP(a, b))` itself; Dinitz, Garnick, and Gyárfás (1992) and Garnick and Dinitz (1995) for rectangular grids; Amar (1993) for `(n - 3)`- and `(n - 4)`-regular graphs; Baril, Kheddouci, and Togni (2005, [PDF](https://jl.baril.u-bourgogne.fr/force.pdf)) and Anholcer and Palmer (2012) for circulants.

---

## 5. Literature Search Scope and Honest Limits

| Source | Coverage and Limits |
|---|---|
| [arXiv](https://arxiv.org/) | Checked irregularity strength and modular irregularity strength queries, including Deng (`arXiv:2612.38543`) and 2026 total-labeling preprints. No matching `C_m □ H` theorem found. |
| [zbMATH](https://zbmath.org/) | Checked modular, Cartesian, regular, and compound-graph queries; retrieved Zbl `0944.05088` defining compound graphs. Some reviews are restricted by license. |
| [Gallian Dynamic Survey (29th ed., 6 Nov 2026)](https://www.combinatorics.org/ojs/index.php/eljc/article/view/DS6) | Checked irregularity and modular irregularity sections. Omits both Togni (1997) and Togni (2000), limiting negative inference. |
| [HAL](https://ube.hal.science/hal-00802760v1), Crossref, Semantic Scholar | Screened titles/abstracts of papers citing Bača et al. (2020) and Togni (2000). Full texts of Togni (2000) and JIMS (2026) were not directly retrieved (anti-bot/access gates). |
| [OEIS `A373895`](https://oeis.org/A373895) | Confirmed hypercube `s(Q_n)` formula citing Ebert et al. (1990), establishing the `Q_5` ordinary overlap. |
| [Zenodo](https://zenodo.org/) & GitHub | Checked public records and repositories for `irregularity strength` and `modular irregularity strength`. No matching `C_m □ H` construction found. |

Search absence is weak negative evidence and cannot exclude non-indexed conference proceedings, theses (such as Togni's 1998 Bordeaux thesis), or unpublished manuscripts.
