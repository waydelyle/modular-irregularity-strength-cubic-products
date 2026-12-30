# Exact Modular Irregularity Strength of C_m □ H via Consecutive-Sum Edge Labeling

> **Scope and Priority Caveat (Ordinary Irregularity Strength):** This proof leads with the **modular irregularity strength** `ms(C_m □ H)`, obtained by constructing an explicit edge labeling whose vertex sums form a consecutive integer interval and applying Lemma 2.2 of Bača, Muthugurupackiam, Kathiresan, and Ramya (2020). While the same labeling simultaneously attains the counting lower bound for the ordinary irregularity strength `s(C_m □ H)`, **no priority claim is made for ordinary `s(C_m □ H)`**. Every Cartesian product `C_m □ H` is a *compound graph* in the sense of O. Togni (2000, *Discrete Math.* 218, 235-243; DOI `10.1016/S0012-365X(99)00305-2`; Zbl `0944.05088`), whose full text could not be read prior to publication. Moreover, ordinary values for specific subfamilies were already known, including the 5-cube `Q_5 = C_4 □ GP(4, 1)` (`s(Q_5) = 8`, Ebert et al. 1990 / OEIS `A373895`) and toroidal grids `C_m □ C_n` (Togni 1997). See [PRIOR_ART.md](PRIOR_ART.md) for full bibliographic details.

---

## 1. Main Theorem and Cubic Corollary

Let `H` be a finite simple `r`-regular graph on `h` vertices (`r >= 2`) admitting a perfect matching `M`. For `m >= 4`, let `G = C_m □ H` be the Cartesian product of the `m`-cycle `C_m` and `H`. Set

```text
d = r + 2,    N = m * h,    K = ceil((N - 1) / d),    q = d - 3 = r - 1.
```

Because `C_m` is simple 2-regular and `H` is simple `r`-regular with a perfect matching, `G` is a finite simple `d`-regular graph on `N` vertices (`d >= 4`, `h` even, `h >= r + 1 >= 4`, `q >= 1`).

**Theorem (Consecutive-Sum Construction and Exact Modular Irregularity Strength).**
Under either of the following sufficient conditions:
1. **Even cycle:** `m >= 4` is even and `2K >= h + d - 5`.
2. **Odd cycle:** `m >= 5` is odd, `4` divides `h`, `K >= h + d - 6`, and either `m >= 7` or `d >= 5`.

there exists an explicit edge labeling `w : E(G) -> {1, 2, ..., K + 1}` whose vertex weights `wt(v) = sum_{e incident v} w(e)` are precisely the `N` consecutive integers `{d, d + 1, ..., d + N - 1}`. Consequently, by Lemma 2.2 of Bača, Muthugurupackiam, Kathiresan, and Ramya (2020) and the `d`-regular counting lower bound,

```text
ms(C_m □ H) = s(C_m □ H) = K + 1 = 1 + ceil((N - 1) / d).
```

**Corollary (Cubic Graphs with a Perfect Matching).**
Let `H` be any finite simple cubic (`3`-regular) graph on `h` vertices admitting a perfect matching, and let `m >= 4`. Put `N = m * h`.
- If `4` divides `N`, then
  ```text
  ms(C_m □ H) = 1 + ceil((N - 1) / 5)
  ```
  (and `s(C_m □ H) = 1 + ceil((N - 1) / 5)` by the same consecutive-sum labeling).
- If `N === 2 (mod 4)`, then `ms(C_m □ H) = infinity` by the known parity obstruction (no ordinary optimum is claimed in this case).

*Verification of the Corollary from the Theorem:* Since `H` is cubic (`r = 3`), we have `d = 5`, `q = 2`, and `h` is even with `h >= 4`.
- When `m >= 4` is even, `4` divides `N = mh`, and `2K >= 2 * (4h - 1) / 5 = h + (3h - 2) / 5 > h = h + d - 5` for every `h >= 4`. Thus Condition 1 holds.
- When `m >= 5` is odd and `4` divides `N = mh`, we must have `4 | h`. Here `d = 5 >= 5`, and `K = ceil((mh - 1) / 5) >= ceil((5h - 1) / 5) = h > h - 1 = h + d - 6`. Thus Condition 2 holds.
- When `m` is odd and `h === 2 (mod 4)`, we have `N === 2 (mod 4)`, so `ms(G) = infinity` by Section 2.

In particular, the cubic corollary applies to every generalized Petersen graph `H = GP(a, b)` (`a >= 3`, `1 <= b < a/2`), using its `a` spokes as the perfect matching `M`. For the Petersen graph `GP(5, 2)` (`h = 10`), this gives `ms(C_m □ GP(5, 2)) = 2m + 1` for every even `m >= 4` and `ms(C_m □ GP(5, 2)) = infinity` for every odd `m >= 3`. It likewise applies to the Heawood graph (`h = 14`, using an incidence matching), prisms, Möbius ladders, bridged cubic graphs with perfect matchings, and disconnected cubic graphs whose components each admit a perfect matching.

**Note on Bača et al. (2020):** This result provides an infinite 5-regular family satisfying `ms(G) = s(G)`. It is **not** a proof of any general `ms = s` conjecture: Bača et al. (2020) made no such conjecture and explicitly gave the star `K_{1,3}` (of order `4`, divisible by `4`) as a counterexample with `s(K_{1,3}) = 3 < 4 = ms(K_{1,3})`.

---

## 2. Lower Bound, Consecutive-Sum Sufficiency, and Parity Obstruction

Let `w : E(G) -> {1, ..., k}` be any edge weighting of a `d`-regular graph `G` on `N` vertices.

1. **Counting lower bound (`k >= K + 1`):** Every vertex weight `wt(v)` lies in `[d, d * k]`. Pairwise distinctness of all `N` vertex weights requires `d * k - d + 1 >= N`, i.e., `d(k - 1) >= N - 1`, hence `k >= 1 + ceil((N - 1) / d) = K + 1`. Because pairwise distinctness modulo `N` implies pairwise distinctness in `Z`, we have `ms(G) >= s(G) >= K + 1`.
2. **Consecutive-sum sufficiency (Bača et al. 2020, Lemma 2.2):** It suffices to construct an edge labeling `w_0 : E(G) -> {0, 1, ..., K}` whose vertex weights are precisely `{0, 1, ..., N - 1}`. Adding `1` to every edge yields `w : E(G) -> {1, ..., K + 1}` with vertex weights `{d, d + 1, ..., d + N - 1}`. These `N` consecutive integers are pairwise distinct in `Z` and form a complete residue system modulo `N`, establishing `ms(G) = s(G) = K + 1`.
3. **Sharp parity obstruction (`N === 2 mod 4`):** For any integer edge weighting `w`, the handshaking identity gives
   ```text
   sum_{v in V(G)} wt(v) = 2 * sum_{e in E(G)} w(e) === 0 (mod 2).
   ```
   If `N` is even and `{wt(v) mod N : v in V(G)} = {0, 1, ..., N - 1}`, then reduction modulo even `N` preserves parity, so
   ```text
   sum_{v in V(G)} wt(v) === sum_{j=0}^{N-1} j = N(N - 1) / 2 (mod 2).
   ```
   When `N === 2 (mod 4)`, both `N / 2` and `N - 1` are odd, so `N(N - 1) / 2` is odd, contradicting `0 === 1 (mod 2)`. Hence `ms(G) = infinity` whenever `N === 2 (mod 4)`. Since `h` is even, `4 | N` is sharp.
4. **Connectivity not required:** Because `d >= 4`, `G` contains no isolated vertices and no `K_2` components even if `H` is disconnected, so both `s(G)` and `ms(G)` remain well-defined.

---

## 3. Common Layer Decomposition

Label the vertices of `H` as `0, 1, ..., h - 1` so that the specified perfect matching is

```text
M = { (j, j + 1) : j in {0, 2, ..., h - 2} }.
```

Write the vertices of `G = C_m □ H` as `(t, u)` with cycle layer `t in {0, 1, ..., m - 1}` and local vertex `u in {0, 1, ..., h - 1}`. Each vertex `(t, u)` has:
- `1` matching edge inside layer `t`,
- `q = r - 1 = d - 3` nonmatching edges inside layer `t`, and
- `2` cycle edges connecting `(t, u)` to `(t - 1 mod m, u)` and `(t + 1 mod m, u)`.

An *interface* between consecutive layers `t` and `t + 1 mod m` consists of all `h` cycle edges `{((t, u), (t + 1 mod m, u)) : 0 <= u < h}`.

Cut `C_m` at two distinct interfaces to split its `m` layers into two paths (arms `A` and `B`) of lengths `a` and `m - a` (`1 <= a <= m - 1`):
- Arm `A` (`s = 0`) visits layers `0, 1, ..., a - 1`.
- Arm `B` (`s = 1`) visits layers `m - 1, m - 2, ..., a`.

Assign every edge in the shared low-cut interface `(0, m - 1)` the label `0`, and every edge in the shared high-cut interface `(a - 1, a)` the label `K`. Every layer will be assigned a distinct rank `R in {0, 1, ..., m - 1}` and constructed so that its `h` vertices realize the exact consecutive weight interval `[R * h, R * h + h - 1]`.

Within any single layer, all `q` nonmatching edges will receive the **same** constant label `z`. Because both endpoints of every nonmatching edge lie in the same layer, this assignment is automatically consistent with zero dependence on the adjacency structure of `H \ M`.

---

## 4. Proof for Even Cycle Length (`m >= 4` even, `2K >= h + d - 5`)

For arm `s in {0, 1}`, set `L_s = floor((m + 2 - 2s) / 4)` pairs of consecutive layers (so `a = 2 * L_0` and `m - a = 2 * L_1`, giving `2(L_0 + L_1) = m`). Pair `i` (`0 <= i < L_s`) on arm `s` receives consecutive ranks

```text
R = 4i + 2s    and    R + 1 = 4i + 2s + 1.
```

Across `s in {0, 1}` and `0 <= i < L_s`, these ranks partition `{0, 1, ..., m - 1}` exactly for both `m = 4t` (`L_0 = L_1 = t`) and `m = 4t + 2` (`L_0 = t + 1`, `L_1 = t`).

Assign constant labels to the inter-pair interfaces bounding pair `i`:

```text
c_i = floor(i * K / L_s),    c_{i+1} = floor((i + 1) * K / L_s).
```

This satisfies `c_0 = 0` at the shared low cut and `c_{L_s} = K` at the shared high cut. The internal interface between the two layers of pair `i` remains free. Define the target intra-layer plus internal-interface budgets:

```text
U = R * h - c_i,    V = (R + 1) * h - c_{i+1}.
```

For each `T in {U, V}`, assign every nonmatching edge inside that layer the constant label

```text
z(T) = min(K, floor(T / q)),
```

and define the residuals `u = U - q * z(U)` and `v = V - q * z(V)`. For each even `j in {0, 2, ..., h - 2}`, set

```text
x = max(0, u + j - K, v + j - K)
```

and assign:
- Internal interface edges at `j` and `j + 1`: labels `x` and `x + 1`.
- Matching edge `(j, j + 1)` in the first layer (rank `R`): label `u + j - x`.
- Matching edge `(j, j + 1)` in the second layer (rank `R + 1`): label `v + j - x`.

**Exact vertex sums.** Direct substitution gives:
- First layer, vertex `j`: `c_i + q * z(U) + x + (u + j - x) = c_i + U + j = R * h + j`.
- First layer, vertex `j + 1`: `c_i + q * z(U) + (x + 1) + (u + j - x) = R * h + j + 1`.
- Second layer, vertex `j`: `c_{i+1} + q * z(V) + x + (v + j - x) = c_{i+1} + V + j = (R + 1) * h + j`.
- Second layer, vertex `j + 1`: `c_{i+1} + q * z(V) + (x + 1) + (v + j - x) = (R + 1) * h + j + 1`.

Thus every layer realizes `[R * h, R * h + h - 1]` bijectively.

**Range verification (`0 <= label <= K`).**
1. Write `m = 4t` or `m = 4t + 2` (`t >= 1`). Since `d >= 4` and `h` is even, `K = ceil((mh - 1) / d) <= mh / 4`, which is at most `t * h` (for `m = 4t`) or `t * h + h / 2` (for `m = 4t + 2`). Hence every inter-pair increment `c_{i+1} - c_i <= ceil(K / L_s)` is at most `h` on a longer or tied arm, and at most `h + h / 2` on the shorter arm (`m = 4t + 2`, `s = 1`, `L_1 = t >= 1`).
2. Within each arm, `U` and `V` strictly increase with `i` because the rank term increases by `4h` while `c_i` increases by at most `1.5h`. At `i = 0`, `U_0 = 0, V_0 = h - c_1 >= 0` (`s = 0`) and `U_0 = 2h, V_0 = 3h - c_1 >= 1.5h` (`s = 1`), so all `U, V >= 0`. Since `V - U = h - (c_{i+1} - c_i) in [-h/2, h]`, we have `|U - V| <= h`. On a longer or tied arm `U <= V` and the final value is `V <= (m - 1)h - K`. On the shorter arm (`m = 4t + 2`, `s = 1`), the final `V` is `(m - 3)h - K` and `U <= V + h / 2 < (m - 1)h - K`. Using `m * h <= d * K + 1`, both `U` and `V` lie in `[0, (d - 1)K - h + 1]`.
3. Because `q = d - 3`, the residual `T - q * z(T)` lies in `[0, max(q - 1, (d - 1)K - h + 1 - qK)] = [0, max(q - 1, 2K - h + 1)]`. By hypothesis `2K >= h + d - 5 = h + q - 2`, so `q - 1 <= 2K - h + 1`, giving `u, v in [0, 2K - h + 1]`. We now show `|u - v| <= K`:
   - If `K < h`, then `2K - h + 1 <= K`, so `u, v in [0, K]` and `|u - v| <= K`.
   - If `K >= h` and both `U, V` are unsaturated (`z(U) = floor(U/q) < K`, `z(V) < K`), then `u, v in [0, q - 1]`. Since `H` is simple, `r <= h - 1`, so `q = r - 1 <= h - 2` and therefore `q - 1 = r - 2 <= h - 3 < h <= K` (by simplicity of `H`), giving `|u - v| <= q - 1 < K`.
   - If `K >= h` and both are saturated (`z(U) = z(V) = K`), then `|u - v| = |U - V| <= h <= K`.
   - If `K >= h` in the mixed case (say `U >= qK` and `V <= qK - 1`), then `U <= V + h <= qK + h - 1`, so `u = U - qK <= h - 1`, while `0 <= v <= q - 1 <= h - 3` (again by simplicity of `H`), giving `|u - v| <= h - 1 < K`.
4. For every even `j in [0, h - 2]`, we have `u + j, v + j in [0, 2K - 1]` and `|(u + j) - (v + j)| = |u - v| <= K` (with `K >= 1` since `N >= 16`). Hence
   ```text
   max(0, u + j - K, v + j - K) <= min(K - 1, u + j, v + j),
   ```
   so the chosen integer `x = max(0, u + j - K, v + j - K)` satisfies `0 <= x <= K - 1`, `1 <= x + 1 <= K`, `0 <= u + j - x <= K`, and `0 <= v + j - x <= K`. Every edge label lies in `[0, K]`.

---

## 5. Proof for Odd Cycle Length (`m >= 5` odd, `4 | h`, `K >= h + d - 6`, and `m >= 7` or `d >= 5`)

Write `m = 2p + 1` (`p >= 2`). Arm `s in {0, 1}` has `L_s = (m + 1 - 2s) / 2` layers (`L_0 = p + 1 >= 3`, `L_1 = p >= 2`; one arm has even length `>= 2` and the other has odd length `>= 3`). Layer `i` (`0 <= i < L_s`) on arm `s` receives rank

```text
R = 2i + s.
```

Across `s in {0, 1}` and `0 <= i < L_s`, these ranks partition `{0, 1, ..., m - 1}`.

Define base interface values along arm `s` (`0 <= i <= L_s`):

```text
c_0 = 0,    c_{L_s} = K,    c_i = min((i - 1 + s) * h, K - 1)   for 1 <= i < L_s.
```

Partition the layers of the even-length arm into consecutive pairs; on the odd-length arm, group the first three layers `(0, 1, 2)` into a single triple and partition the remaining layers into consecutive pairs. Mark the internal interface of every pair and both internal interfaces `(i = 1, i = 2)` of the triple. Every marked interface is strictly internal (`1 <= i <= L_s - 1`).

For each interface `i` along arm `s`:
- If interface `i` is unmarked, assign label `c_i` to all `h` edges.
- If interface `i` is marked, assign `c_i` to edges at even local vertices `j`, and `c_i + 1` to edges at odd local vertices `j + 1`.

Every layer is incident to exactly one marked interface, except the middle layer (`i = 1`) of the triple, which is incident to two marked interfaces.

For each layer `i` (rank `R`) bounded by interfaces `i` and `i + 1`, set

```text
T = R * h - c_i - c_{i+1},    z(T) = min(K, floor(T / q)),    u = T - q * z(T).
```

Assign label `z(T)` to all `q` nonmatching edges inside layer `i`. For the matching edges `(j, j + 1)` inside layer `i`:
- In every layer except the middle layer of the triple, assign label `u + j` to `(j, j + 1)` for each even `j in {0, 2, ..., h - 2}`.
- In the middle layer of the triple, using `4 | h`, for each `j in {0, 4, ..., h - 4}` assign label `u + j` to `(j, j + 1)` and label `u + j + 1` to `(j + 2, j + 3)`.

**Exact vertex sums.**
- In any layer incident to one marked interface, vertex `j` (even) receives `c_i + c_{i+1} + q * z(T) + (u + j) = R * h + j`, and vertex `j + 1` (odd) receives `c_i + c_{i+1} + 1 + q * z(T) + (u + j) = R * h + j + 1`.
- In the middle layer of the triple (incident to two marked interfaces), each block of four vertices `(j, j + 1, j + 2, j + 3)` receives:
  - vertex `j` (even): `R * h + j`,
  - vertex `j + 1` (odd, `+2` from two marked interfaces): `R * h + j + 2`,
  - vertex `j + 2` (even, matching edge `u + j + 1`): `R * h + j + 1`,
  - vertex `j + 3` (odd, `+2` from two marked interfaces, matching edge `u + j + 1`): `R * h + j + 3`.

Thus `{R * h + j, R * h + j + 2, R * h + j + 1, R * h + j + 3} = {R * h + j, R * h + j + 1, R * h + j + 2, R * h + j + 3}`, realizing `[R * h, R * h + h - 1]` bijectively.

**Range verification (`0 <= label <= K`).**
1. Because `K >= h + d - 6 >= 2`, every marked interface label `c_i` lies in `[0, K - 1]` and `c_i + 1` lies in `[1, K]`.
2. At `i = L_s - 1`, we have `(L_s - 2 + s) * h = (m - 3) * h / 2` on **both** arms. We claim `(m - 3) * h / 2 >= K - 1`. Since `K - 1 = floor((mh - 2) / d) <= (mh - 2) / d`, it suffices that `d(m - 3)h >= 2(mh - 2)`, i.e., `((d - 2)m - 3d)h + 4 >= 0`.
   - If `m >= 7` and `d >= 4`, then `(d - 2)m - 3d >= 7(d - 2) - 3d = 4d - 14 >= 2 > 0`.
   - If `m = 5` and `d >= 5`, then `(d - 2) * 5 - 3d = 2d - 10 >= 0`.
   Hence `c_{L_s - 1} = K - 1` on both arms (including the boundary `L_1 = 2` at `m = 5, s = 1`).
3. Every step satisfies `0 <= c_{i+1} - c_i <= h` for `0 <= i < L_s`, including the final step `c_{L_s} - c_{L_s - 1} = 1 <= h`.
4. At `i = 0`, `T_0 = 0 - 0 - 0 = 0` (`s = 0`) and `T_0 = h - 0 - c_1 >= 0` (`s = 1`). Between consecutive layers, `T_{i+1} - T_i = 2h - (c_{i+2} - c_i) >= 2h - 2h = 0`, so `T_i` is nonnegative and nondecreasing on both arms.
5. The maximum `T` occurs at `s = 0, i = L_0 - 1` (`R = m - 1`):
   ```text
   T_{max} = (m - 1) * h - (K - 1) - K = m * h - h - 2K + 1 <= (d - 2) * K - h + 2,
   ```
   using `m * h <= d * K + 1`.
6. Consequently, `u = T - q * z(T)` satisfies
   ```text
   0 <= u <= max(q - 1, (d - 2)K - h + 2 - qK) = max(q - 1, K - h + 2) = K - h + 2,
   ```
   since `K >= h + d - 6 = h + q - 3` implies `q - 1 <= K - h + 2`.
7. In normal layers, every matching edge label `u + j` (`0 <= j <= h - 2`) lies in `[0, u + h - 2] <= [0, K]`. In the middle layer of the triple, the matching labels `u + j` and `u + j + 1` (`0 <= j <= h - 4`) lie in `[0, u + h - 3] <= [0, K - 1]`.

Every edge label lies in `[0, K]`. Adding `1` to every edge completes the proof.

---

## 6. Remarks on Sharpness and Invariance

- **Sharpness of `m >= 7` or `d >= 5`:** At `(m, h, d) = (5, 12, 4)` (`r = 2`), `K = ceil(59/4) = 15`, and `(m - 3)h/2 = 12 < 14 = K - 1`, so `c_{L-1} = 12` instead of `14` and the odd-length formula produces a matching label of `16 > K = 15`. The hypothesis `m >= 7 or d >= 5` is therefore exact for this construction.
- **Structural invariance:** Because every nonmatching edge inside a layer receives the same constant label `z(T)`, no assumption is made on the adjacency structure of `H \ M`. Relabeling matched pairs, swapping pair endpoints, rotating or reflecting `C_m`, changing the chosen perfect matching `M`, or using disconnected or bridged regular factors `H` all yield valid consecutive-sum labelings immediately.
