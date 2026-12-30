# Exact Modular Irregularity Strength of Cartesian Products C_m □ H for Cubic Graphs with a Perfect Matching

**Author:** Wayde Lyle, Independent (Isle of Man) | ORCID [`0009-0002-3379-4540`](https://orcid.org/0009-0002-3379-4540)

---

## Main Result

Let `H` be any finite simple cubic (`3`-regular) graph on `h` vertices admitting a perfect matching, let `m >= 4`, and put `N = m * h`. For the Cartesian product `C_m □ H`:

- **If `4` divides `N`**, we give an explicit edge labeling with consecutive vertex sums `{5, 6, ..., N + 4}`, establishing the exact **modular irregularity strength** (via Lemma 2.2 of Bača, Muthugurupackiam, Kathiresan, and Ramya, 2020):

  ```text
  ms(C_m □ H) = 1 + ceil((N - 1) / 5)
  ```

  (and simultaneously `s(C_m □ H) = 1 + ceil((N - 1) / 5)` for the ordinary irregularity strength).

- **If `N === 2 (mod 4)`**, then `ms(C_m □ H) = infinity` by the known parity obstruction (no ordinary optimum is claimed in this case).

In particular, `H` may be any generalized Petersen graph `GP(a, b)` (`a >= 3`, `1 <= b < a/2`), the Heawood graph, a prism, a Möbius ladder, a bridged cubic graph with a perfect matching, or a disconnected union of cubic graphs with perfect matchings. For the Petersen graph `GP(5, 2)` (`h = 10`), this gives `ms(C_m □ GP(5, 2)) = 2m + 1` for every even `m >= 4` and `ms = infinity` for every odd `m >= 3`. More generally, [paper/PROOF.md](paper/PROOF.md) establishes the same consecutive-sum construction for finite simple `r`-regular graphs `H` (`r >= 2`) with a perfect matching under explicit arithmetic thresholds (`d = r + 2`, `ms = 1 + ceil((N - 1) / d)`).

![Consecutive vertex sums modulo 80 for C_5 □ GP(8, 3)](figures/diagnostic.png)

---

## Important Priority Caveat (Ordinary Irregularity Strength `s`)

**No priority claim is made for the ordinary irregularity strength `s(C_m □ H)`.**

1. **Unread Togni (2000) compound-graph overlap:** Under the definition quoted in zbMATH review [Zbl `0944.05088`](https://zbmath.org/1453331) of O. Togni, *"Irregularity strength and compound graphs"*, *Discrete Mathematics* 218 (2000), 235-243 (DOI [`10.1016/S0012-365X(99)00305-2`](https://doi.org/10.1016/S0012-365X(99)00305-2)), a compound graph of two graphs `A` and `B` is obtained by replacing each vertex of `A` by a copy of `B` and adding a perfect matching between copies corresponding to adjacent vertices of `A`. Taking `A = C_m`, `B = H`, and identity matchings yields `C_m □ H`, so **every graph in our theorem is a compound graph in Togni's (2000) sense**. The full text of Togni (2000) could not be retrieved without encountering an automated access gate on ScienceDirect and therefore remains unread here; until it is read through normal browser access, ordinary-`s` priority is not claimed, and implicit consecutive-sum consequences (or automatic consecutiveness when `N === 16 mod 20`) cannot be ruled out.
2. **Known ordinary subcases:** The ordinary value was already known for the 5-cube `Q_5 = C_4 □ GP(4, 1)` (`s(Q_5) = 8`, inside the headline cubic family) and higher hypercubes `Q_n = C_4 □ Q_{n-2}` (Ebert et al. 1990 / [OEIS `A373895`](https://oeis.org/A373895)), as well as for all toroidal grids `C_m □ C_n` in the `r = 2` case of the general theorem (Togni 1997).
3. **Deng (December 2026) and exactness:** K. Deng ([`arXiv:2612.38543`](https://arxiv.org/abs/2612.38543), v1 23 Dec / v2 28 Dec 2026) is an unrefereed preprint claiming the Faudree-Lehel conjecture `s(G) <= n/delta + C` with an unspecified constant `C`. Our contribution is therefore strictly **exactness**, and specifically **exact modular irregularity strength `ms`** (for ordinary `s`, our family also satisfies Deng's Conjecture 11).
4. **No `ms = s` conjecture in Bača et al. (2020):** Bača, Muthugurupackiam, Kathiresan, and Ramya (*EJGTA* 8(2), 2020, 435-443, DOI [`10.5614/ejgta.2020.8.2.19`](https://doi.org/10.5614/ejgta.2020.8.2.19)) never conjectured `ms(G) = s(G)` when `4 | N`; they gave `K_{1,3}` as a counterexample (`s(K_{1,3}) = 3 < 4 = ms(K_{1,3})`) and posed Problem 2 asking to characterize graphs with `ms(G) > s(G)`.
5. **Qualified `C_100 □ Petersen` comparison:** For `C_100 □ GP(5, 2)` (`N = 1000`), our exact value `ms = 201` improves on the generic bounds `509` (ordinary `N/2 + 9`) and `1000` (derived modular comparator from Anholcer, Cichacz, and Milanič 2012, Theorem 1.1). These are **generic bounds only**; Togni's (2000) compound-graph bound for ordinary `s` remains unread.

Full bibliographic context, including Gallian's *Dynamic Survey* (29th edition, 6 November 2026, which omits both Togni 1997 and Togni 2000) and the corona-product papers (Ariyanti et al. 2026, which also assumes a regular graph with a perfect matching, and Barack et al. 2024), is documented in [paper/PRIOR_ART.md](paper/PRIOR_ART.md).

---

## Repository Contents

| Path | Description |
|---|---|
| [paper/PROOF.md](paper/PROOF.md) | Complete self-contained proof leading with exact `ms(C_m □ H)` via consecutive-sum edge labeling and Bača et al. (2020) Lemma 2.2. |
| [paper/PRIOR_ART.md](paper/PRIOR_ART.md) | Literature review, Zbl `0944.05088` compound-graph disclosure, Ebert et al. (1990) & Togni (1997) overlaps, Deng (`arXiv:2612.38543`), Gallian (29th ed.), and corona-product citations. |
| [witnesses/](witnesses/) | 41 archived verified product witnesses totaling `12,964` vertices and `95,186` edges (`GP`, Heawood/Fano, complete, and complete bipartite factors). |
| [verification/verify_all.py](verification/verify_all.py) | Standalone clean-room Python 3 verifier (standard library only): checks all 41 witnesses, replays the proof constructively on adversarial cubic & general `r`-regular graphs, runs scalar parameter sweeps, and executes 14 hostile negative controls plus 600 single-edge perturbations. |
| [data/dead_end_ledger.csv](data/dead_end_ledger.csv) | Structured ledger of all 41 product witnesses, controls, 7,250 scalar checks, and discarded draft formula experiments. |
| [figures/diagnostic.png](figures/diagnostic.png) | Publication figure illustrating the 80 consecutive vertex sums modulo 80 for `C_5 □ GP(8, 3)` (`ms = 17`), generated by [figures/generate_figure.py](figures/generate_figure.py). |
| [SHA256SUMS](SHA256SUMS) | SHA-256 integrity manifest covering all non-manifest repository files. |
| [.zenodo.json](.zenodo.json) | Zenodo archival metadata. |

---

## Quick Verification

Requires only Python 3 (standard library) for full mathematical verification; regenerating `figures/diagnostic.png` additionally uses Pillow (`PIL`).

```bash
# 1. Verify archive integrity (all non-manifest files)
shasum -a 256 -c SHA256SUMS

# 2. Run the full clean-room verification suite
python3 verification/verify_all.py

# 3. (Optional) Regenerate figures/diagnostic.png from witnesses/C5_GP_8_3.txt
python3 figures/generate_figure.py
```

### Witness File Format

Each witness in [witnesses/](witnesses/) begins with a header line `<GRAPH_ID> <N> <K_OPT>` followed by one `<u v weight>` triple per unordered edge:
- `C<m>_GP_<a>_<b>`: `C_m □ GP(a, b)` (`h = 2a`, cubic, `d = 5`; local indices `2j` outer, `2j + 1` inner, spokes `(2j, 2j + 1)`).
- `C<m>_FANO_7_3`: `C_m □ Heawood` (`h = 14`, cubic, `d = 5`; Fano `PG(2, 2)` point-line incidence graph, matched pairs `(2j, 2j + 1)`).
- `C<m>_K_<a>_0`: `C_m □ K_{2a}` (`h = 2a`, `(2a - 1)`-regular, `d = 2a + 1`).
- `C<m>_BIP_<a>_0`: `C_m □ K_{a,a}` (`h = 2a`, `a`-regular, `d = a + 2`).

Vertex IDs are `layer * h + local_index` (`0`-indexed).

---

## Citation

```bibtex
@software{lyle2026modular_irregularity_cubic_products,
  author       = {Lyle, Wayde},
  title        = {Exact Modular Irregularity Strength of Cartesian Products C\_m [] H for Cubic Graphs with a Perfect Matching},
  year         = {2026},
  version      = {v1.0.0},
  url          = {https://github.com/waydelyle/modular-irregularity-strength-cubic-products},
  license      = {MIT}
}
```

## License

MIT License. See [LICENSE](LICENSE).
