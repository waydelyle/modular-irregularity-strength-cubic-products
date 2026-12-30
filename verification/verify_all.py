#!/usr/bin/env python3
"""
Clean-room verification suite for:
  Exact Modular Irregularity Strength of Cartesian Products C_m [] H
  for Cubic Graphs with a Perfect Matching (and r-Regular Matched Factors).

Standard library only. Independently verifies:
  1. All 41 archived product witnesses in witnesses/ (12,964 vertices, 95,186 edges).
  2. Fresh clean-room constructive replay directly from paper/PROOF.md across
     diverse adversarial cubic and general r-regular matched graphs.
  3. Scalar parameter sweeps (7,250 admitted general tuples + extended cubic sweep).
  4. 14 hostile negative controls (including K_{1,3} counterexample s=3 < ms=4,
     parity obstruction N = 2 mod 4, mod-N collisions without Z collisions,
     and 600 exhaustive single-edge +/-1 perturbations).
  5. CSV structural audit of data/dead_end_ledger.csv.
"""

from __future__ import annotations

import csv
import itertools
import math
import pathlib
import re
import sys
from typing import Dict, List, Sequence, Set, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
WITNESS_DIR = ROOT / "witnesses"
LEDGER_PATH = ROOT / "data" / "dead_end_ledger.csv"


def ceil_div(num: int, den: int) -> int:
    return (num + den - 1) // den


def k_opt(n: int, d: int) -> int:
    """Counting lower bound 1 + ceil((N - 1)/d) for a d-regular graph on N vertices."""
    return 1 + ceil_div(n - 1, d)


# ---------------------------------------------------------------------------
# Independent Graph Builders (from mathematical definitions)
# ---------------------------------------------------------------------------

def build_cartesian_with_cycle(m: int, h: int, h_edges: Set[Tuple[int, int]]) -> Set[Tuple[int, int]]:
    """Build exact edge set of C_m [] H on vertices {0, ..., m*h - 1}."""
    if m < 3:
        raise ValueError(f"Cycle length must be >= 3, got {m}")
    edges: Set[Tuple[int, int]] = set()
    for t in range(m):
        base = t * h
        for u, v in h_edges:
            if u == v or not (0 <= u < h and 0 <= v < h):
                raise ValueError(f"Invalid H edge ({u}, {v})")
            a, b = (base + u, base + v) if u < v else (base + v, base + u)
            edges.add((a, b))
        nxt = ((t + 1) % m) * h
        for u in range(h):
            a, b = (base + u, nxt + u) if base + u < nxt + u else (nxt + u, base + u)
            edges.add((a, b))
    return edges


def build_h_from_witness_id(name: str) -> Tuple[int, int, int, Set[Tuple[int, int]]]:
    """Reconstruct (m, h, r, E(H)) independently from a witness graph ID."""
    parts = name.split("_")
    if len(parts) != 4 or not parts[0].startswith("C"):
        raise ValueError(f"Malformed product graph ID: {name}")
    m = int(parts[0][1:])
    fam = parts[1]
    a = int(parts[2])
    b = int(parts[3])
    if m < 4 or a < 2:
        raise ValueError(f"Out-of-domain parameters in {name}")
    h = 2 * a
    h_edges: Set[Tuple[int, int]] = set()

    if fam == "GP":
        if not (1 <= b and 2 * b < a):
            raise ValueError(f"Invalid GP parameters ({a}, {b})")
        r = 3
        for j in range(a):
            # Spoke (2j, 2j+1)
            h_edges.add((2 * j, 2 * j + 1))
            # Outer cycle: 2j -- 2((j+1)%a)
            u, v = 2 * j, 2 * ((j + 1) % a)
            h_edges.add((min(u, v), max(u, v)))
            # Inner star: (2j+1) -- (2((j+b)%a)+1)
            u, v = 2 * j + 1, 2 * ((j + b) % a) + 1
            h_edges.add((min(u, v), max(u, v)))
    elif fam == "FANO":
        if (a, b) != (7, 3):
            raise ValueError(f"Invalid FANO parameters ({a}, {b})")
        r = 3
        # Fano plane PG(2, 2) incidence: point p incident to lines {p, (p+1)%7, (p+3)%7}
        # Verify Fano axioms explicitly: 7 points, 7 lines, 3 per line, unique line per pair.
        lines = [{p, (p + 1) % 7, (p + 3) % 7} for p in range(7)]
        for p1, p2 in itertools.combinations(range(7), 2):
            common = [l_idx for l_idx, pts in enumerate(lines) if p1 in pts and p2 in pts]
            if len(common) != 1:
                raise RuntimeError("Fano axiom failure")
        for p in range(7):
            for l_idx in lines[p]:
                u, v = 2 * p, 2 * l_idx + 1
                h_edges.add((min(u, v), max(u, v)))
    elif fam == "K":
        if b != 0:
            raise ValueError(f"Invalid K parameter b={b}")
        r = h - 1
        for u, v in itertools.combinations(range(h), 2):
            h_edges.add((u, v))
    elif fam == "BIP":
        if b != 0:
            raise ValueError(f"Invalid BIP parameter b={b}")
        r = a
        for u in range(0, h, 2):
            for v in range(1, h, 2):
                h_edges.add((min(u, v), max(u, v)))
    else:
        raise ValueError(f"Unknown graph family {fam}")

    verify_h_regular_matched(h, r, h_edges)
    return m, h, r, h_edges


def verify_h_regular_matched(h: int, r: int, h_edges: Set[Tuple[int, int]]) -> None:
    """Confirm H is simple, r-regular, and contains the canonical matching {(2j, 2j+1)}."""
    if h % 2 != 0 or h < r + 1:
        raise ValueError(f"Invalid H order h={h} for r={r}")
    deg = [0] * h
    for u, v in h_edges:
        if u == v or not (0 <= u < v < h):
            raise ValueError(f"Invalid edge ({u}, {v}) in H")
        deg[u] += 1
        deg[v] += 1
    if any(x != r for x in deg):
        raise ValueError(f"H is not {r}-regular: degrees={set(deg)}")
    for j in range(0, h, 2):
        if (j, j + 1) not in h_edges:
            raise ValueError(f"Missing canonical matching edge ({j}, {j+1})")


def verify_labeling_edges(
    n: int,
    d: int,
    expected_edges: Set[Tuple[int, int]],
    weighted_edges: Sequence[Tuple[int, int, int]],
    cap: int,
    require_optimal: bool = True,
    require_consecutive: bool = True,
) -> List[int]:
    """Verify an edge labeling independently for topology, cap, ordinary s, and modular ms."""
    if len(expected_edges) * 2 != n * d:
        raise ValueError("Expected graph is not d-regular")
    if require_optimal and cap != k_opt(n, d):
        raise ValueError(f"cap_not_optimal: got {cap}, expected {k_opt(n, d)}")

    remaining = set(expected_edges)
    sums = [0] * n
    deg = [0] * n

    for u, v, w in weighted_edges:
        if u == v:
            raise ValueError(f"self_loop: ({u}, {v})")
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"vertex_out_of_range: ({u}, {v})")
        e = (u, v) if u < v else (v, u)
        if e not in remaining:
            if e in expected_edges:
                raise ValueError(f"duplicate_edge: {e}")
            raise ValueError(f"non_edge: {e}")
        remaining.remove(e)
        if not (1 <= w <= cap):
            raise ValueError(f"weight_out_of_range: w={w} not in [1, {cap}]")
        sums[u] += w
        sums[v] += w
        deg[u] += 1
        deg[v] += 1

    if remaining:
        raise ValueError(f"missing_edges: {len(remaining)} missing")
    if any(x != d for x in deg):
        raise ValueError(f"wrong_degree: {set(deg)} != {{{d}}}")

    # Ordinary irregularity check (pairwise distinct sums in Z)
    if len(set(sums)) != n:
        raise ValueError(f"ordinary_collision: distinct={len(set(sums))}/{n}")

    # Modular irregularity check (complete residue system mod N)
    seen: Dict[int, int] = {}
    for v, s in enumerate(sums):
        res = s % n
        if res in seen:
            prev = seen[res]
            raise ValueError(
                f"modular_collision: residue {res} at vertices {prev},{v} (sums {sums[prev]},{s})"
            )
        seen[res] = v
    if len(seen) != n:
        raise ValueError(f"incomplete_residues: {len(seen)}/{n}")

    if require_consecutive:
        lo = min(sums)
        if lo != d or sorted(sums) != list(range(d, d + n)):
            raise ValueError(f"non_consecutive_sums: min={lo}, max={max(sums)}")

    return sums


# ---------------------------------------------------------------------------
# Part 1: Verify All 41 Archived Product Witnesses
# ---------------------------------------------------------------------------

def parse_witness_file(path: pathlib.Path) -> Tuple[str, int, int, List[Tuple[int, int, int]]]:
    with open(path, "r", encoding="ascii") as f:
        lines = [ln.strip() for ln in f if ln.strip()]
    header = lines[0].split()
    if len(header) != 3:
        raise ValueError(f"Malformed header in {path.name}")
    name = header[0]
    n = int(header[1])
    cap = int(header[2])
    edges: List[Tuple[int, int, int]] = []
    for ln in lines[1:]:
        toks = ln.split()
        if len(toks) != 3:
            raise ValueError(f"Malformed edge line in {path.name}: {ln}")
        u, v, w = int(toks[0]), int(toks[1]), int(toks[2])
        edges.append((u, v, w))
    return name, n, cap, edges


def verify_archived_witnesses() -> Tuple[int, int, int]:
    files = sorted(WITNESS_DIR.glob("*.txt"))
    if len(files) != 41:
        raise RuntimeError(f"Expected 41 witness files, found {len(files)}")

    total_v = 0
    total_e = 0
    cubic_mod5: Set[int] = set()

    for path in files:
        name, n, cap, weighted_edges = parse_witness_file(path)
        if path.stem != name:
            raise ValueError(f"Filename mismatch: {path.stem} != {name}")
        m, h, r, h_edges = build_h_from_witness_id(name)
        if m * h != n:
            raise ValueError(f"Order mismatch in {name}: {n} != {m*h}")
        d = r + 2
        expected_edges = build_cartesian_with_cycle(m, h, h_edges)
        verify_labeling_edges(n, d, expected_edges, weighted_edges, cap)
        total_v += n
        total_e += len(weighted_edges)
        if r == 3:
            cubic_mod5.add(n % 5)

    if total_v != 12964 or total_e != 95186:
        raise RuntimeError(f"Unexpected totals: V={total_v}, E={total_e}")
    print(
        f"[PASS] Part 1 (Archived Witnesses): 41/41 verified | "
        f"vertices={total_v:,} | edges={total_e:,} | cubic N mod 5 covered={sorted(cubic_mod5)}"
    )
    return len(files), total_v, total_e


# ---------------------------------------------------------------------------
# Part 2: Clean-Room Constructive Replay Directly from paper/PROOF.md
# ---------------------------------------------------------------------------

def construct_proof_labeling(
    m: int, h: int, r: int, h_edges: Set[Tuple[int, int]]
) -> Tuple[int, List[Tuple[int, int, int]]]:
    """
    Exact constructive implementation of Sections 3, 4, and 5 of paper/PROOF.md.
    Returns (cap = K + 1, list of (u, v, w) edges in {1, ..., K + 1}).
    """
    verify_h_regular_matched(h, r, h_edges)
    if m < 4 or r < 2:
        raise ValueError(f"Out of theorem domain: m={m}, r={r}")
    d = r + 2
    n = m * h
    q = d - 3
    K = ceil_div(n - 1, d)

    # Map every edge of G to its zero-based label in {0, ..., K}
    labels: Dict[Tuple[int, int], int] = {}

    def set_edge(u: int, v: int, val: int) -> None:
        e = (u, v) if u < v else (v, u)
        if e in labels:
            raise RuntimeError(f"Edge {e} assigned twice")
        labels[e] = val

    def set_interface(t1: int, t2: int, vals: Sequence[int]) -> None:
        b1, b2 = t1 * h, t2 * h
        for u in range(h):
            set_edge(b1 + u, b2 + u, vals[u])

    def set_layer_nonmatching(t: int, z_val: int) -> None:
        base = t * h
        for u, v in h_edges:
            if u % 2 == 0 and v == u + 1:
                continue  # matching edge
            set_edge(base + u, base + v, z_val)

    def set_layer_matching(t: int, m_vals: Sequence[int]) -> None:
        base = t * h
        for idx, val in enumerate(m_vals):
            j = 2 * idx
            set_edge(base + j, base + j + 1, val)

    if m % 2 == 0:
        if 2 * K < h + d - 5:
            raise ValueError(f"Even condition 2K >= h+d-5 failed: 2K={2*K}, rhs={h+d-5}")
        L0 = (m + 2) // 4
        L1 = m // 4
        a = 2 * L0
        # Shared cuts
        set_interface(0, m - 1, [0] * h)
        set_interface(a - 1, a, [K] * h)

        arms = [
            (0, L0, list(range(0, a))),
            (1, L1, list(range(m - 1, a - 1, -1))),
        ]
        for s, L, layers in arms:
            for i in range(L):
                R = 4 * i + 2 * s
                c_i = (i * K) // L
                c_next = ((i + 1) * K) // L
                t_first = layers[2 * i]
                t_second = layers[2 * i + 1]

                # Inter-pair interface after pair i (if strictly internal to arm)
                if i + 1 < L:
                    set_interface(t_second, layers[2 * i + 2], [c_next] * h)

                U = R * h - c_i
                V = (R + 1) * h - c_next
                zU = min(K, U // q)
                zV = min(K, V // q)
                u_res = U - q * zU
                v_res = V - q * zV

                set_layer_nonmatching(t_first, zU)
                set_layer_nonmatching(t_second, zV)

                inter_vals = [0] * h
                match_first = []
                match_second = []
                for j in range(0, h, 2):
                    x = max(0, u_res + j - K, v_res + j - K)
                    inter_vals[j] = x
                    inter_vals[j + 1] = x + 1
                    match_first.append(u_res + j - x)
                    match_second.append(v_res + j - x)

                set_interface(t_first, t_second, inter_vals)
                set_layer_matching(t_first, match_first)
                set_layer_matching(t_second, match_second)
    else:
        if h % 4 != 0 or K < h + d - 6 or not (m >= 7 or d >= 5):
            raise ValueError(f"Odd conditions failed for (m={m}, h={h}, d={d}, K={K})")
        L0 = (m + 1) // 2
        L1 = (m - 1) // 2
        a = L0
        set_interface(0, m - 1, [0] * h)
        set_interface(a - 1, a, [K] * h)

        arms = [
            (0, L0, list(range(0, a))),
            (1, L1, list(range(m - 1, a - 1, -1))),
        ]
        for s, L, layers in arms:
            c = [0] * (L + 1)
            c[0] = 0
            c[L] = K
            for i in range(1, L):
                c[i] = min((i - 1 + s) * h, K - 1)

            if L % 2 == 0:
                marked = set(range(1, L, 2))
                triple_mid = None
            else:
                marked = {1, 2} | set(range(4, L, 2))
                triple_mid = 1

            # Set all internal interfaces along the arm
            for i in range(1, L):
                if i in marked:
                    vals = [c[i] + (u % 2) for u in range(h)]
                else:
                    vals = [c[i]] * h
                set_interface(layers[i - 1], layers[i], vals)

            # Set layer nonmatching and matching edges
            for i in range(L):
                R = 2 * i + s
                T = R * h - c[i] - c[i + 1]
                zT = min(K, T // q)
                u_res = T - q * zT
                t_layer = layers[i]
                set_layer_nonmatching(t_layer, zT)

                match_vals = []
                if i == triple_mid:
                    for j in range(0, h, 4):
                        match_vals.append(u_res + j)
                        match_vals.append(u_res + j + 1)
                else:
                    for j in range(0, h, 2):
                        match_vals.append(u_res + j)
                set_layer_matching(t_layer, match_vals)

    weighted_edges = [(u, v, val + 1) for (u, v), val in sorted(labels.items())]
    return K + 1, weighted_edges


# --- Adversarial Cubic & General r-Regular Graph Factories ---

def make_k4() -> Tuple[int, Set[Tuple[int, int]]]:
    return 4, {(u, v) for u, v in itertools.combinations(range(4), 2)}


def make_k33() -> Tuple[int, Set[Tuple[int, int]]]:
    return 6, {(min(u, v), max(u, v)) for u in (0, 2, 4) for v in (1, 3, 5)}


def make_gp(a: int, b: int) -> Tuple[int, Set[Tuple[int, int]]]:
    _, h, _, edges = build_h_from_witness_id(f"C4_GP_{a}_{b}")
    return h, edges


def make_prism(a: int) -> Tuple[int, Set[Tuple[int, int]]]:
    return make_gp(a, 1)


def make_mobius_ladder(a: int) -> Tuple[int, Set[Tuple[int, int]]]:
    """Mobius ladder M_{2a} (a >= 3), cubic on 2a vertices with rung matching {(2j, 2j+1)}."""
    h = 2 * a
    edges: Set[Tuple[int, int]] = set()
    # Cycle around 2a vertices with rungs between opposite vertices j and j+a.
    # Map ring index p in [0..a-1] -> 2p, and p+a -> 2p+1 so rungs are (2p, 2p+1).
    ring = [2 * p for p in range(a)] + [2 * p + 1 for p in range(a)]
    for idx in range(h):
        u, v = ring[idx], ring[(idx + 1) % h]
        edges.add((min(u, v), max(u, v)))
    for p in range(a):
        edges.add((2 * p, 2 * p + 1))
    return h, edges


def disjoint_union(graphs: Sequence[Tuple[int, Set[Tuple[int, int]]]]) -> Tuple[int, Set[Tuple[int, int]]]:
    offset = 0
    out: Set[Tuple[int, int]] = set()
    for h, edges in graphs:
        for u, v in edges:
            out.add((u + offset, v + offset))
        offset += h
    return offset, out


def make_cubic_from_2factor(cycle_lengths: Sequence[int]) -> Tuple[int, Set[Tuple[int, int]]]:
    """
    Build a simple cubic graph whose complement of the canonical matching M = {(2j, 2j+1)}
    is a disjoint union of cycles of the specified lengths (all >= 3, sum even).
    """
    h = sum(cycle_lengths)
    assert h % 2 == 0
    # Place cycle vertices consecutively, then pair vertices across distance h/2 so no matching edge
    # duplicates a 2-factor edge (safe whenever every cycle length >= 3 and h >= 6; for h=4 use K4).
    # Instead, build vertex permutation mapping matching pairs to (2j, 2j+1).
    # Assign each vertex in the 2-factor to a pair slot such that no cycle edge joins two vertices of same pair.
    # Simple general rule: cycle vertices indexed 0..h-1 in order; pair p with p + h//2 (mod h).
    # Two consecutive vertices in a cycle have distance 1 along 0..h-1 (or L-1 for wrap-around).
    # As long as no cycle length equals h//2 + 1? Even simpler: verify no collision directly!
    half = h // 2
    # Try cyclic shift pairings until simple (guaranteed for all our test cycle_lengths)
    raw_cycle_edges: List[Tuple[int, int]] = []
    pos = 0
    for L in cycle_lengths:
        for i in range(L):
            raw_cycle_edges.append((pos + i, pos + (i + 1) % L))
        pos += L
    raw_set = {(min(u, v), max(u, v)) for u, v in raw_cycle_edges}
    for shift in range(2, half + 1):
        # Construct greedy disjoint pairs at distance >= 2 if half works directly
        if shift == half:
            pairs = [(i, i + half) for i in range(half)]
            if all((min(u, v), max(u, v)) not in raw_set for u, v in pairs):
                remap = {}
                for idx, (u, v) in enumerate(pairs):
                    remap[u] = 2 * idx
                    remap[v] = 2 * idx + 1
                edges = {(min(remap[u], remap[v]), max(remap[u], remap[v])) for u, v in raw_set}
                for j in range(0, h, 2):
                    edges.add((j, j + 1))
                return h, edges
    raise RuntimeError(f"Could not construct 2-factor cubic graph for {cycle_lengths}")


def make_bridged_cubic_10() -> Tuple[int, Set[Tuple[int, int]]]:
    """
    1-bridge cubic graph on h = 10 vertices with a perfect matching:
    Two copies of (K_4 minus one edge, subdivided by one vertex = 5 vertices each) joined by a bridge.
    The bridge itself is a matching edge!
    """
    # Left 5-vertex block: vertices 0,1,2,3 (K4 minus (0,1)) + vertex 4 adjacent to 0,1 and bridge to 5.
    # Right 5-vertex block: vertices 6,7,8,9 (K4 minus (6,7)) + vertex 5 adjacent to 6,7 and bridge to 4.
    # Perfect matching: (4,5), (0,2), (1,3), (6,8), (7,9).
    raw_edges = [
        (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (0, 4), (1, 4),
        (4, 5),
        (6, 8), (6, 9), (7, 8), (7, 9), (8, 9), (6, 5), (7, 5),
    ]
    pairs = [(4, 5), (0, 2), (1, 3), (6, 8), (7, 9)]
    remap = {}
    for idx, (u, v) in enumerate(pairs):
        remap[u] = 2 * idx
        remap[v] = 2 * idx + 1
    edges = {(min(remap[u], remap[v]), max(remap[u], remap[v])) for u, v in raw_edges}
    return 10, edges


def make_bridged_cubic_16() -> Tuple[int, Set[Tuple[int, int]]]:
    """
    2-bridge cubic graph on h = 16 vertices (4 | h, so valid for odd m too) with a perfect matching:
    Two 5-vertex K4-e+v endcaps joined by a central 6-vertex prism-minus-edge bridge chain.
    """
    # Endcap A: 0..4 (bridge at 4), Center: 5..10 (6 vertices: two triangles (5,6,7) and (8,9,10)
    # joined by (6,8), (7,9), with bridges (4,5) and (10,11)), Endcap B: 11..15 (bridge at 11).
    # Wait: in Center, deg(5)=3 (4,6,7), deg(6)=3 (5,7,8), deg(7)=3 (5,6,9),
    # deg(8)=3 (6,9,10), deg(9)=3 (7,8,10), deg(10)=3 (8,9,11). All degree 3!
    # Perfect matching: (0,2), (1,3), (4,5), (6,7), (8,9), (10,11), (12,14), (13,15).
    raw_edges = [
        (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (0, 4), (1, 4),
        (4, 5),
        (5, 6), (5, 7), (6, 7), (6, 8), (7, 9), (8, 9), (8, 10), (9, 10),
        (10, 11),
        (12, 14), (12, 15), (13, 14), (13, 15), (14, 15), (12, 11), (13, 11),
    ]
    pairs = [(0, 2), (1, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 14), (13, 15)]
    remap = {}
    for idx, (u, v) in enumerate(pairs):
        remap[u] = 2 * idx
        remap[v] = 2 * idx + 1
    edges = {(min(remap[u], remap[v]), max(remap[u], remap[v])) for u, v in raw_edges}
    return 16, edges


def make_cycle_r2(h: int) -> Tuple[int, Set[Tuple[int, int]]]:
    """Even cycle C_h (r=2) with canonical matching {(2j, 2j+1)}."""
    assert h >= 4 and h % 2 == 0
    edges = {(min(i, (i + 1) % h), max(i, (i + 1) % h)) for i in range(h)}
    return h, edges


def make_hypercube(dim: int) -> Tuple[int, Set[Tuple[int, int]]]:
    """Hypercube Q_dim (dim >= 2) with canonical matching {(2j, 2j+1)} along bit 0."""
    h = 1 << dim
    edges: Set[Tuple[int, int]] = set()
    for x in range(h):
        for b in range(dim):
            y = x ^ (1 << b)
            if x < y:
                edges.add((x, y))
    return h, edges


def verify_clean_room_replay() -> int:
    cubic_graphs: List[Tuple[str, Tuple[int, Set[Tuple[int, int]]]]] = [
        ("K4", make_k4()),
        ("K3,3", make_k33()),
        ("Q3=GP(4,1)", make_gp(4, 1)),
        ("Petersen=GP(5,2)", make_gp(5, 2)),
        ("GP(8,3)", make_gp(8, 3)),
        ("Prism_3", make_prism(3)),
        ("Prism_5", make_prism(5)),
        ("Mobius_6", make_mobius_ladder(3)),
        ("Mobius_8", make_mobius_ladder(4)),
        ("Mobius_10", make_mobius_ladder(5)),
        ("2xK4_disconn", disjoint_union([make_k4(), make_k4()])),
        ("3xK4_disconn", disjoint_union([make_k4(), make_k4(), make_k4()])),
        ("K4+K3,3_disconn", disjoint_union([make_k4(), make_k33()])),
        ("K4+Pet_disconn", disjoint_union([make_k4(), make_gp(5, 2)])),
        ("Mixed_C3+C4+C5", make_cubic_from_2factor([3, 4, 5])),
        ("AllOdd_3+3+5+5", make_cubic_from_2factor([3, 3, 5, 5])),
        ("AllOdd_3+5+5+7", make_cubic_from_2factor([3, 5, 5, 7])),
        ("Bridge1_h10", make_bridged_cubic_10()),
        ("Bridge2_h16", make_bridged_cubic_16()),
    ]

    tested = 0
    even_mod5: Set[int] = set()
    odd_mod5: Set[int] = set()

    for label, (h, h_edges) in cubic_graphs:
        ms_list = [4, 6, 8, 10, 12]
        if h % 4 == 0:
            ms_list += [5, 7, 9, 11, 13]
        for m in ms_list:
            cap, weighted = construct_proof_labeling(m, h, 3, h_edges)
            expected = build_cartesian_with_cycle(m, h, h_edges)
            verify_labeling_edges(m * h, 5, expected, weighted, cap)
            tested += 1
            if m % 2 == 0:
                even_mod5.add((m * h) % 5)
            else:
                odd_mod5.add((m * h) % 5)
            # Check known Q_5 = C_4 [] GP(4, 1) value s(Q_5) = 8 (Ebert et al. 1990)
            if label == "Q3=GP(4,1)" and m == 4:
                assert cap == 8, f"Expected ms=s=8 for Q_5, got {cap}"

    # Verify general r-regular boundary cases:
    # (a) Tori C_m [] C_h (r=2, d=4) matching Togni (1997) s = ceil((mh+3)/4)
    for m in (4, 6, 7, 8, 9, 10):
        for h in (4, 6, 8, 12):
            if m % 2 == 1 and h % 4 != 0:
                continue
            _, h_edges = make_cycle_r2(h)
            cap, weighted = construct_proof_labeling(m, h, 2, h_edges)
            expected = build_cartesian_with_cycle(m, h, h_edges)
            verify_labeling_edges(m * h, 4, expected, weighted, cap)
            assert cap == ceil_div(m * h + 3, 4)
            tested += 1

    # (b) Hypercubes Q_4, Q_5, Q_6 via C_4 [] Q_{n-2} (matching OEIS A373895)
    for dim, expected_s in ((4, 5), (5, 8), (6, 12)):
        h, h_edges = make_hypercube(dim - 2)
        r = dim - 2
        cap, weighted = construct_proof_labeling(4, h, r, h_edges)
        expected = build_cartesian_with_cycle(4, h, h_edges)
        verify_labeling_edges(4 * h, r + 2, expected, weighted, cap)
        assert cap == expected_s, f"Q_{dim} expected {expected_s}, got {cap}"
        tested += 1

    # (c) Tight boundary hits: 2K == h + d - 5 (C_4 [] K_6, C_4 [] K_{5,5}) and K == h + d - 6 (C_9 [] K_{6,6})
    for m, name, (h, r, h_edges) in [
        (4, "K6", (6, 5, {(u, v) for u, v in itertools.combinations(range(6), 2)})),
        (4, "K5,5", (10, 5, {(min(u, v), max(u, v)) for u in range(0, 10, 2) for v in range(1, 10, 2)})),
        (9, "K6,6", (12, 6, {(min(u, v), max(u, v)) for u in range(0, 12, 2) for v in range(1, 12, 2)})),
    ]:
        K = ceil_div(m * h - 1, r + 2)
        if m % 2 == 0:
            assert 2 * K == h + (r + 2) - 5
        else:
            assert K == h + (r + 2) - 6
        cap, weighted = construct_proof_labeling(m, h, r, h_edges)
        expected = build_cartesian_with_cycle(m, h, h_edges)
        verify_labeling_edges(m * h, r + 2, expected, weighted, cap)
        tested += 1

    assert even_mod5 == {0, 1, 2, 3, 4}, f"Incomplete even N mod 5: {even_mod5}"
    assert odd_mod5 == {0, 1, 2, 3, 4}, f"Incomplete odd N mod 5: {odd_mod5}"
    print(
        f"[PASS] Part 2 (Clean-Room Proof Replay): {tested}/{tested} adversarial & boundary products verified | "
        f"even & odd N mod 5 = 5/5 | Q_4=5, Q_5=8, Q_6=12 matched"
    )
    return tested


# ---------------------------------------------------------------------------
# Part 3: Scalar Parameter Sweeps
# ---------------------------------------------------------------------------

def check_scalar_constraints(m: int, h: int, d: int) -> bool:
    """Verify every arithmetic inequality of Sections 4 and 5 for a tuple (m, h, d)."""
    n = m * h
    q = d - 3
    K = ceil_div(n - 1, d)
    if m % 2 == 0:
        for s in (0, 1):
            L = (m + 2 - 2 * s) // 4
            for i in range(L):
                R = 4 * i + 2 * s
                c_i = (i * K) // L
                c_next = ((i + 1) * K) // L
                U = R * h - c_i
                V = (R + 1) * h - c_next
                if U < 0 or V < 0:
                    return False
                zU = min(K, U // q)
                zV = min(K, V // q)
                u_res = U - q * zU
                v_res = V - q * zV
                if not (0 <= zU <= K and 0 <= zV <= K):
                    return False
                for j in (0, h - 2):
                    x = max(0, u_res + j - K, v_res + j - K)
                    if not (0 <= x <= K - 1 and 0 <= u_res + j - x <= K and 0 <= v_res + j - x <= K):
                        return False
    else:
        for s in (0, 1):
            L = (m + 1 - 2 * s) // 2
            c = [0] + [min((i - 1 + s) * h, K - 1) for i in range(1, L)] + [K]
            if any(not (0 <= val <= K) for val in c):
                return False
            if any(val > K - 1 for val in c[1:L]):
                return False
            triple_mid = 1 if (L % 2 == 1) else None
            for i in range(L):
                R = 2 * i + s
                T = R * h - c[i] - c[i + 1]
                if T < 0:
                    return False
                zT = min(K, T // q)
                u_res = T - q * zT
                if not (0 <= zT <= K):
                    return False
                max_match = u_res + (h - 3 if i == triple_mid else h - 2)
                if u_res < 0 or max_match > K:
                    return False
    return True


def verify_scalar_sweeps() -> Tuple[int, int]:
    # Standard general sweep matching dead_end_ledger.csv: m in 4..40, even h in 4..40, d in 4..h+1
    admitted_general = 0
    for m in range(4, 41):
        for h in range(4, 41, 2):
            for d in range(4, h + 2):
                K = ceil_div(m * h - 1, d)
                if m % 2 == 0:
                    ok = (2 * K >= h + d - 5)
                else:
                    ok = (h % 4 == 0 and K >= h + d - 6 and (m >= 7 or d >= 5))
                if ok:
                    if not check_scalar_constraints(m, h, d):
                        raise RuntimeError(f"Scalar constraint failure at m={m}, h={h}, d={d}")
                    admitted_general += 1

    if admitted_general != 7250:
        raise RuntimeError(f"Expected 7,250 admitted scalar cases, got {admitted_general}")

    # Extended cubic sweep (d = 5): m in 4..120, even h in 4..100 with 4 | mh
    cubic_cases = 0
    for m in range(4, 121):
        for h in range(4, 101, 2):
            if (m * h) % 4 != 0:
                continue
            if not check_scalar_constraints(m, h, 5):
                raise RuntimeError(f"Cubic scalar failure at m={m}, h={h}")
            cubic_cases += 1

    print(
        f"[PASS] Part 3 (Scalar Sweeps): general sweep={admitted_general:,}/7,250 | "
        f"extended cubic sweep={cubic_cases:,}/{cubic_cases:,}"
    )
    return admitted_general, cubic_cases


# ---------------------------------------------------------------------------
# Part 4: 14 Hostile Negative Controls + 600 Unit Perturbations
# ---------------------------------------------------------------------------

def expect_reject(fn, expected_substr: str, label: str) -> None:
    try:
        fn()
    except ValueError as exc:
        if expected_substr not in str(exc):
            raise RuntimeError(f"{label}: expected {expected_substr!r}, got {exc!r}") from exc
        return
    raise RuntimeError(f"{label}: unexpectedly accepted!")


def verify_negative_controls() -> None:
    # Load baseline archived witnesses for controlled mutations
    _, n_pet, k_pet, edges_pet = parse_witness_file(WITNESS_DIR / "C4_GP_5_2.txt")
    m, h, r, h_edges_pet = build_h_from_witness_id("C4_GP_5_2")
    exp_pet = build_cartesian_with_cycle(m, h, h_edges_pet)

    _, n_k4, k_k4, edges_k4 = parse_witness_file(WITNESS_DIR / "C4_K_2_0.txt")
    m, h, r, h_edges_k4 = build_h_from_witness_id("C4_K_2_0")
    exp_k4 = build_cartesian_with_cycle(m, h, h_edges_k4)

    _, n_gp8, k_gp8, edges_gp8 = parse_witness_file(WITNESS_DIR / "C5_GP_8_3.txt")
    m, h, r, h_edges_gp8 = build_h_from_witness_id("C5_GP_8_3")
    exp_gp8 = build_cartesian_with_cycle(m, h, h_edges_gp8)

    _, n_gp8_7, k_gp8_7, edges_gp8_7 = parse_witness_file(WITNESS_DIR / "C7_GP_8_3.txt")
    m, h, r, h_edges_gp8_7 = build_h_from_witness_id("C7_GP_8_3")
    exp_gp8_7 = build_cartesian_with_cycle(m, h, h_edges_gp8_7)

    # NC1: Duplicate ordinary vertex weight (+1 in-range edit on C4_GP_5_2)
    mut1 = list(edges_pet)
    idx_inc = next(i for i, (_, _, w) in enumerate(mut1) if w < k_pet)
    u, v, w = mut1[idx_inc]
    mut1[idx_inc] = (u, v, w + 1)
    expect_reject(lambda: verify_labeling_edges(n_pet, 5, exp_pet, mut1, k_pet), "ordinary_collision", "NC1")

    # NC2: Duplicate ordinary vertex weight (-1 in-range edit on C4_GP_5_2)
    mut2 = list(edges_pet)
    idx_dec = next(i for i, (_, _, w) in enumerate(mut2) if w > 1)
    u, v, w = mut2[idx_dec]
    mut2[idx_dec] = (u, v, w - 1)
    expect_reject(lambda: verify_labeling_edges(n_pet, 5, exp_pet, mut2, k_pet), "ordinary_collision", "NC2")

    # NC3: C_8 control (Baca et al. 2020 Thm 2.6) - positive passes, corrupt fails mod 8 ONLY
    c8_exp = {(i, (i + 1) % 8) if i < (i + 1) % 8 else ((i + 1) % 8, i) for i in range(8)}
    c8_good = [(0, 1, 5), (1, 2, 4), (2, 3, 4), (3, 4, 3), (4, 5, 2), (5, 6, 2), (6, 7, 1), (7, 0, 1)]
    verify_labeling_edges(8, 2, c8_exp, c8_good, 5)
    c8_bad = [(0, 1, 5), (1, 2, 5), (2, 3, 4), (3, 4, 3), (4, 5, 2), (5, 6, 2), (6, 7, 1), (7, 0, 1)]
    expect_reject(lambda: verify_labeling_edges(8, 2, c8_exp, c8_bad, 5), "modular_collision", "NC3")

    # NC4: In-cap mod-N collision WITHOUT a Z collision on a cubic product (C7_GP_8_3, N=112, cap=24)
    mut4 = list(edges_gp8_7)
    found_edge = False
    for i, (u, v, w) in enumerate(mut4):
        if (min(u, v), max(u, v)) == (48, 49):
            mut4[i] = (u, v, 22)  # strictly in [1, 24]
            found_edge = True
            break
    assert found_edge
    expect_reject(
        lambda: verify_labeling_edges(n_gp8_7, 5, exp_gp8_7, mut4, k_gp8_7, require_consecutive=False),
        "modular_collision",
        "NC4",
    )

    # NC5: Out-of-range edge weight > K_opt
    mut5 = list(edges_pet)
    u, v, _ = mut5[0]
    mut5[0] = (u, v, k_pet + 1)
    expect_reject(lambda: verify_labeling_edges(n_pet, 5, exp_pet, mut5, k_pet), "weight_out_of_range", "NC5")

    # NC6: Edge weight 0 (< 1)
    mut6 = list(edges_pet)
    u, v, _ = mut6[0]
    mut6[0] = (u, v, 0)
    expect_reject(lambda: verify_labeling_edges(n_pet, 5, exp_pet, mut6, k_pet), "weight_out_of_range", "NC6")

    # NC7: Missing edge
    mut7 = list(edges_k4[:-1])
    expect_reject(lambda: verify_labeling_edges(n_k4, 5, exp_k4, mut7, k_k4), "missing_edges", "NC7")

    # NC8: Duplicate edge
    mut8 = list(edges_k4[:-1]) + [edges_k4[0]]
    expect_reject(lambda: verify_labeling_edges(n_k4, 5, exp_k4, mut8, k_k4), "duplicate_edge", "NC8")

    # NC9: Self-loop injection
    mut9 = list(edges_k4) + [(0, 0, 1)]
    expect_reject(lambda: verify_labeling_edges(n_k4, 5, exp_k4, mut9, k_k4), "self_loop", "NC9")

    # NC10: Suboptimal cap (cap = K_opt + 1)
    expect_reject(lambda: verify_labeling_edges(n_k4, 5, exp_k4, edges_k4, k_k4 + 1), "cap_not_optimal", "NC10")

    # NC11: Non-cubic / non-regular graph rejected
    non_cubic_h = {(0, 1), (2, 3), (0, 2), (1, 3), (0, 3)}  # K_4 minus one edge (degrees 2,2,3,3)
    expect_reject(lambda: construct_proof_labeling(4, 4, 3, non_cubic_h), "not 3-regular", "NC11")

    # NC12: Parity obstruction N = 2 (mod 4) (impossible for ms)
    for m_odd in (3, 5, 7, 9, 101):
        N_odd = 10 * m_odd
        assert N_odd % 4 == 2
        assert ((N_odd * (N_odd - 1)) // 2) % 2 == 1
    # Exhaustive brute-force proof on C_6 (N = 6 = 2 mod 4): 0/15,625 weightings in {1..5}^6 cover Z_6
    c6_mod_hits = 0
    for ws in itertools.product(range(1, 6), repeat=6):
        sums = [(ws[i] + ws[(i + 1) % 6]) % 6 for i in range(6)]
        if len(set(sums)) == 6:
            c6_mod_hits += 1
    assert c6_mod_hits == 0, f"Impossible: found {c6_mod_hits} modular labelings of C_6"

    # NC13: Excluded parameter boundary (m=5, h=12, d=4) fails odd-length bound (max label 16 > K=15)
    assert not check_scalar_constraints(5, 12, 4), "NC13: (5,12,4) must fail odd-length constraints"

    # NC14: K_{1,3} counterexample (Baca et al. 2020): 4 | N yet s(K_{1,3}) = 3 < 4 = ms(K_{1,3})
    k13_ord_at_3 = 0
    k13_mod_at_3 = 0
    for a, b, c in itertools.product(range(1, 4), repeat=3):
        sums = [a, b, c, a + b + c]
        if len(set(sums)) == 4:
            k13_ord_at_3 += 1
        if len({x % 4 for x in sums}) == 4:
            k13_mod_at_3 += 1
    assert k13_ord_at_3 > 0 and k13_mod_at_3 == 0, "NC14: K_{1,3} must have s=3 and ms>3"
    # Confirm ms(K_{1,3}) = 4 via edge weights (1, 2, 4) -> sums (1, 2, 4, 7) === (1, 2, 0, 3) mod 4
    k13_sums_4 = [1, 2, 4, 1 + 2 + 4]
    assert {x % 4 for x in k13_sums_4} == {0, 1, 2, 3}

    # Exhaustive single-edge +/-1 perturbations on C4_GP_5_2 (200) and C5_GP_8_3 (400) = 600 total
    perturb_rejected = 0
    for n_cur, k_cur, exp_cur, base_edges in (
        (n_pet, k_pet, exp_pet, edges_pet),
        (n_gp8, k_gp8, exp_gp8, edges_gp8),
    ):
        # Also confirm edge-order reversal and endpoint swapping PASS
        swapped = [(v, u, w) for (u, v, w) in reversed(base_edges)]
        verify_labeling_edges(n_cur, 5, exp_cur, swapped, k_cur)
        for i in range(len(base_edges)):
            u, v, w = base_edges[i]
            for delta in (-1, 1):
                mut = list(base_edges)
                mut[i] = (u, v, w + delta)
                try:
                    verify_labeling_edges(n_cur, 5, exp_cur, mut, k_cur, require_consecutive=False)
                except ValueError:
                    perturb_rejected += 1
                else:
                    raise RuntimeError(f"Perturbation ({u},{v}) {delta:+d} unexpectedly passed")

    assert perturb_rejected == 600
    print(
        "[PASS] Part 4 (Hostile Negative Controls): 14/14 controls verified "
        "(incl. K_{1,3} s=3 < ms=4, N=2 mod 4 parity, mod-N without Z collision) | "
        "600/600 +/-1 perturbations rejected | order/endpoint invariance PASS"
    )


# ---------------------------------------------------------------------------
# Part 5: CSV Ledger Structure Audit
# ---------------------------------------------------------------------------

def verify_ledger() -> None:
    with open(LEDGER_PATH, "r", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        if len(header) != 8:
            raise RuntimeError(f"Unexpected ledger header width: {len(header)}")
        product_names: List[str] = []
        row_count = 0
        for row in reader:
            if len(row) != 8:
                raise RuntimeError(f"Non-uniform ledger row at line {row_count + 2}: {len(row)} cols")
            row_count += 1
            if row[0] == "product":
                product_names.append(row[1])
    witness_names = sorted(p.stem for p in WITNESS_DIR.glob("*.txt"))
    if sorted(product_names) != witness_names:
        raise RuntimeError("Ledger product rows do not match archived witnesses/")
    print(
        f"[PASS] Part 5 (Ledger CSV Audit): {row_count:,} data rows, uniform 8 columns, "
        f"41/41 product rows matched witnesses/"
    )


def main() -> int:
    print("=== Clean-Room Verification: Modular Irregularity Strength of C_m [] H ===")
    verify_archived_witnesses()
    verify_clean_room_replay()
    verify_scalar_sweeps()
    verify_negative_controls()
    verify_ledger()
    print("=== ALL VERIFICATION CHECKS PASSED 100% ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
