#!/usr/bin/env python3
"""
Clean-room verification suite for:
  Exact Modular Irregularity Strength of Cartesian Products C_m [] H
  for Cubic Graphs with a Perfect Matching (and r-Regular Matched Factors).

Independently verifies:
  1. All 41 archived product witnesses in witnesses/ (12,964 vertices, 95,186 edges).
  2. Fresh clean-room constructive replay directly from paper/PROOF.md across
     diverse adversarial cubic and general r-regular matched graphs.
  3. Scalar parameter sweeps (7,250 admitted general tuples + extended cubic sweep).
  4. 14 hostile negative controls (including K_{1,3} counterexample s=3 < ms=4,
     parity obstruction N = 2 mod 4, mod-N collisions without Z collisions,
     and 600 exhaustive single-edge +/-1 perturbations).
  5. CSV structural audit of data/dead_end_ledger.csv.
  6. Release integrity: zero-exclusion repository inventory scan (including
     strict .git validation), sorted LF-only SHA256SUMS, pinned immutable
     release digests, closed-schema .zenodo.json + ORCID checksum, and full
     PNG structural + Pillow verification of figures/diagnostic.png.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import ast
import csv
import itertools
import os
import pathlib
import re
import struct
import tempfile
import zlib
from typing import Dict, List, Optional, Sequence, Set, Tuple

_THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from release_guard import (
    EXPECTED_TRACKED_FILES,
    IMMUTABLE_RELEASE_SHA256,
    RELEASE_VERSION,
    _validate_git_ref_name,
    decode_utf8_lf_strict,
    dumps_json_strict,
    parse_json_strict,
    python_subprocess_cmd,
    read_regular_file_bytes,
    require,
    require_bool,
    require_int,
    require_str,
    resolve_posix_path_strict,
    safe_int_repr,
    scan_repository_inventory,
    split_lf_lines,
    validate_orcid_iso7064,
    validate_png_bytes,
    validate_zenodo_metadata,
    verify_immutable_digests,
    verify_sha256sums,
)

ROOT = _THIS_DIR.parent
WITNESS_DIR = ROOT / "witnesses"
LEDGER_PATH = ROOT / "data" / "dead_end_ledger.csv"

_WITNESS_ID_RE = re.compile(
    r"\AC([1-9][0-9]*)_(GP|FANO|K|BIP)_([1-9][0-9]*)_(0|[1-9][0-9]*)\Z"
)
_WITNESS_HEADER_RE = re.compile(
    r"\A(C[1-9][0-9]*_(?:GP|FANO|K|BIP)_[1-9][0-9]*_(?:0|[1-9][0-9]*)) ([1-9][0-9]*) ([1-9][0-9]*)\Z"
)
_WITNESS_EDGE_RE = re.compile(r"\A(0|[1-9][0-9]*) (0|[1-9][0-9]*) ([1-9][0-9]*)\Z")
_WITNESS_FILENAME_RE = re.compile(
    r"\AC[1-9][0-9]*_(?:GP|FANO|K|BIP)_[1-9][0-9]*_(?:0|[1-9][0-9]*)\.txt\Z"
)


def ceil_div(num: int, den: int) -> int:
    require_int(num, "num")
    require_int(den, "den")
    if den <= 0:
        raise ValueError(f"den must be positive, got {safe_int_repr(den)}")
    return (num + den - 1) // den


def k_opt(n: int, d: int) -> int:
    """Counting lower bound 1 + ceil((N - 1)/d) for a d-regular graph on N vertices."""
    require_int(n, "n")
    require_int(d, "d")
    if n < 1:
        raise ValueError(f"n must be >= 1, got {safe_int_repr(n)}")
    if d < 1:
        raise ValueError(f"d must be >= 1, got {safe_int_repr(d)}")
    return 1 + ceil_div(n - 1, d)


def _validate_edge_collection(edges: object, label: str) -> List[Tuple[int, int]]:
    if isinstance(edges, (str, bytes, bytearray)) or not hasattr(edges, "__iter__"):
        raise ValueError(f"{label} must be an iterable of (u, v) exact-int pairs")
    normalized: List[Tuple[int, int]] = []
    for item in edges:
        if type(item) is not tuple or len(item) != 2:
            raise ValueError(f"{label} entries must be 2-tuples of exact ints")
        u, v = item
        require_int(u, f"{label} endpoint u")
        require_int(v, f"{label} endpoint v")
        normalized.append((u, v))
    return normalized


# ---------------------------------------------------------------------------
# Independent Graph Builders (from mathematical definitions)
# ---------------------------------------------------------------------------


def build_cartesian_with_cycle(
    m: int, h: int, h_edges: Set[Tuple[int, int]]
) -> Set[Tuple[int, int]]:
    """Build exact edge set of C_m [] H on vertices {0, ..., m*h - 1}."""
    require_int(m, "m")
    require_int(h, "h")
    if m < 3:
        raise ValueError(f"Cycle length must be >= 3, got {safe_int_repr(m)}")
    if h < 2:
        raise ValueError(f"Factor order h must be >= 2, got {safe_int_repr(h)}")
    edge_list = _validate_edge_collection(h_edges, "h_edges")

    edges: Set[Tuple[int, int]] = set()
    for t in range(m):
        base = t * h
        for u, v in edge_list:
            if u == v or not (0 <= u < h and 0 <= v < h):
                raise ValueError(
                    f"Invalid H edge ({safe_int_repr(u)}, {safe_int_repr(v)})"
                )
            a, b = (base + u, base + v) if u < v else (base + v, base + u)
            edges.add((a, b))
        nxt = ((t + 1) % m) * h
        for u in range(h):
            a, b = (base + u, nxt + u) if base + u < nxt + u else (nxt + u, base + u)
            edges.add((a, b))
    return edges


def build_h_from_witness_id(name: str) -> Tuple[int, int, int, Set[Tuple[int, int]]]:
    """Reconstruct (m, h, r, E(H)) independently from a witness graph ID."""
    require_str(name, "name")
    match = _WITNESS_ID_RE.fullmatch(name)
    if match is None:
        raise ValueError(f"Malformed product graph ID: {name!r}")
    m = int(match.group(1))
    fam = match.group(2)
    a = int(match.group(3))
    b = int(match.group(4))
    if m < 4 or a < 2:
        raise ValueError(f"Out-of-domain parameters in {name!r}")
    h = 2 * a
    h_edges: Set[Tuple[int, int]] = set()

    if fam == "GP":
        if not (1 <= b and 2 * b < a):
            raise ValueError(f"Invalid GP parameters ({a}, {b})")
        r = 3
        for j in range(a):
            h_edges.add((2 * j, 2 * j + 1))
            u, v = 2 * j, 2 * ((j + 1) % a)
            h_edges.add((min(u, v), max(u, v)))
            u, v = 2 * j + 1, 2 * ((j + b) % a) + 1
            h_edges.add((min(u, v), max(u, v)))
    elif fam == "FANO":
        if (a, b) != (7, 3):
            raise ValueError(f"Invalid FANO parameters ({a}, {b})")
        r = 3
        lines = [{p, (p + 1) % 7, (p + 3) % 7} for p in range(7)]
        for p1, p2 in itertools.combinations(range(7), 2):
            common = [l_idx for l_idx, pts in enumerate(lines) if p1 in pts and p2 in pts]
            require(len(common) == 1, "Fano axiom failure")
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
        raise ValueError(f"Unknown graph family {fam!r}")

    verify_h_regular_matched(h, r, h_edges)
    return m, h, r, h_edges


def verify_h_regular_matched(h: int, r: int, h_edges: Set[Tuple[int, int]]) -> None:
    """Confirm H is simple, r-regular, and contains the canonical matching {(2j, 2j+1)}."""
    require_int(h, "h")
    require_int(r, "r")
    if r < 1 or h % 2 != 0 or h < r + 1:
        raise ValueError(
            f"Invalid H order h={safe_int_repr(h)} for r={safe_int_repr(r)}"
        )
    edge_list = _validate_edge_collection(h_edges, "h_edges")
    seen_edges: Set[Tuple[int, int]] = set()
    deg = [0] * h
    for u, v in edge_list:
        if u == v or not (0 <= u < v < h):
            raise ValueError(
                f"Invalid edge ({safe_int_repr(u)}, {safe_int_repr(v)}) in H"
            )
        if (u, v) in seen_edges:
            raise ValueError(f"Duplicate edge ({u}, {v}) in H")
        seen_edges.add((u, v))
        deg[u] += 1
        deg[v] += 1
    if any(x != r for x in deg):
        raise ValueError(f"H is not {r}-regular: degrees={sorted(set(deg))}")
    for j in range(0, h, 2):
        if (j, j + 1) not in seen_edges:
            raise ValueError(f"Missing canonical matching edge ({j}, {j + 1})")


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
    require_int(n, "n")
    require_int(d, "d")
    require_int(cap, "cap")
    require_bool(require_optimal, "require_optimal")
    require_bool(require_consecutive, "require_consecutive")

    if n < 2:
        raise ValueError(f"n must be >= 2, got {safe_int_repr(n)}")
    if d < 1:
        raise ValueError(f"d must be >= 1, got {safe_int_repr(d)}")
    if cap < 1:
        raise ValueError(f"cap must be >= 1, got {safe_int_repr(cap)}")

    exp_list = _validate_edge_collection(expected_edges, "expected_edges")
    expected_norm: Set[Tuple[int, int]] = set()
    for u, v in exp_list:
        if u == v or not (0 <= u < n and 0 <= v < n):
            raise ValueError(
                f"invalid_expected_edge: ({safe_int_repr(u)}, {safe_int_repr(v)})"
            )
        e = (u, v) if u < v else (v, u)
        if e in expected_norm:
            raise ValueError(f"duplicate_expected_edge: {e}")
        expected_norm.add(e)

    if len(expected_norm) * 2 != n * d:
        raise ValueError("Expected graph is not d-regular")
    if require_optimal and cap != k_opt(n, d):
        raise ValueError(
            f"cap_not_optimal: got {safe_int_repr(cap)}, expected {k_opt(n, d)}"
        )

    if isinstance(weighted_edges, (str, bytes, bytearray)) or not hasattr(
        weighted_edges, "__iter__"
    ):
        raise ValueError("weighted_edges must be an iterable of (u, v, w) exact-int triples")

    remaining = set(expected_norm)
    sums = [0] * n
    deg = [0] * n

    for item in weighted_edges:
        if type(item) is not tuple or len(item) != 3:
            raise ValueError("Each weighted edge must be a 3-tuple of exact ints")
        u, v, w = item
        require_int(u, "edge endpoint u")
        require_int(v, "edge endpoint v")
        require_int(w, "edge weight w")
        if u == v:
            raise ValueError(f"self_loop: ({safe_int_repr(u)}, {safe_int_repr(v)})")
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(
                f"vertex_out_of_range: ({safe_int_repr(u)}, {safe_int_repr(v)})"
            )
        e = (u, v) if u < v else (v, u)
        if e not in remaining:
            if e in expected_norm:
                raise ValueError(f"duplicate_edge: {e}")
            raise ValueError(f"non_edge: {e}")
        remaining.remove(e)
        if not (1 <= w <= cap):
            raise ValueError(
                f"weight_out_of_range: w={safe_int_repr(w)} not in [1, {safe_int_repr(cap)}]"
            )
        sums[u] += w
        sums[v] += w
        deg[u] += 1
        deg[v] += 1

    if remaining:
        raise ValueError(f"missing_edges: {len(remaining)} missing")
    if any(x != d for x in deg):
        raise ValueError(f"wrong_degree: {sorted(set(deg))} != [{d}]")

    if len(set(sums)) != n:
        raise ValueError(f"ordinary_collision: distinct={len(set(sums))}/{n}")

    seen: Dict[int, int] = {}
    for v, s in enumerate(sums):
        res = s % n
        if res in seen:
            prev = seen[res]
            raise ValueError(
                f"modular_collision: residue {res} at vertices {prev},{v} "
                f"(sums {sums[prev]},{s})"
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


def parse_witness_bytes(
    raw: bytes, label: str = "witness"
) -> Tuple[str, int, int, List[Tuple[int, int, int]]]:
    """Strictly parse canonical LF-only witness bytes without .splitlines()."""
    text = decode_utf8_lf_strict(
        raw, label=label, allow_tab=False, require_trailing_lf=True
    )
    lines = split_lf_lines(text, require_trailing_lf=True)
    if len(lines) < 2:
        raise ValueError(f"{label}: witness must contain header and edges")
    hdr_match = _WITNESS_HEADER_RE.fullmatch(lines[0])
    if hdr_match is None:
        raise ValueError(f"Malformed header in {label}: {lines[0]!r}")
    name = hdr_match.group(1)
    n = int(hdr_match.group(2))
    cap = int(hdr_match.group(3))

    edges: List[Tuple[int, int, int]] = []
    for idx, ln in enumerate(lines[1:], start=2):
        em = _WITNESS_EDGE_RE.fullmatch(ln)
        if em is None:
            raise ValueError(f"Malformed edge line {idx} in {label}: {ln!r}")
        edges.append((int(em.group(1)), int(em.group(2)), int(em.group(3))))
    return name, n, cap, edges


def parse_witness_file(
    path: str | pathlib.Path,
    *,
    bytes_cache: Optional[Dict[str, bytes]] = None,
    cache_key: Optional[str] = None,
) -> Tuple[str, int, int, List[Tuple[int, int, int]]]:
    """Read and parse a witness regular file via non-blocking single-read I/O."""
    raw = read_regular_file_bytes(path, cache=bytes_cache, cache_key=cache_key)
    label = cache_key if cache_key is not None else str(path)
    return parse_witness_bytes(raw, label=label)


def verify_archived_witnesses(
    repo_root: pathlib.Path = ROOT,
    bytes_cache: Optional[Dict[str, bytes]] = None,
) -> Tuple[int, int, int]:
    witness_dir = resolve_posix_path_strict(
        str(repo_root / "witnesses"), expect="directory"
    )
    try:
        entries = sorted(os.listdir(str(witness_dir)))
    except OSError as exc:
        raise ValueError(f"Cannot list witnesses directory: {exc}") from exc

    txt_names: List[str] = []
    for fname in entries:
        if _WITNESS_FILENAME_RE.fullmatch(fname) is None:
            raise ValueError(f"Unexpected entry in witnesses/: {fname!r}")
        txt_names.append(fname)

    if len(txt_names) != 41:
        raise ValueError(f"Expected 41 witness files, found {len(txt_names)}")

    total_v = 0
    total_e = 0
    cubic_mod5: Set[int] = set()

    for fname in txt_names:
        rel_key = f"witnesses/{fname}"
        path = witness_dir / fname
        name, n, cap, weighted_edges = parse_witness_file(
            path, bytes_cache=bytes_cache, cache_key=rel_key
        )
        if fname != f"{name}.txt":
            raise ValueError(f"Filename mismatch: {fname!r} != {name + '.txt'!r}")
        m, h, r, h_edges = build_h_from_witness_id(name)
        if m * h != n:
            raise ValueError(f"Order mismatch in {name}: {n} != {m * h}")
        d = r + 2
        expected_edges = build_cartesian_with_cycle(m, h, h_edges)
        verify_labeling_edges(n, d, expected_edges, weighted_edges, cap)
        total_v += n
        total_e += len(weighted_edges)
        if r == 3:
            cubic_mod5.add(n % 5)

    if total_v != 12964 or total_e != 95186:
        raise ValueError(f"Unexpected totals: V={total_v}, E={total_e}")
    print(
        f"[PASS] Part 1 (Archived Witnesses): 41/41 verified | "
        f"vertices={total_v:,} | edges={total_e:,} | cubic N mod 5 covered={sorted(cubic_mod5)}"
    )
    return len(txt_names), total_v, total_e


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
    require_int(m, "m")
    require_int(h, "h")
    require_int(r, "r")
    verify_h_regular_matched(h, r, h_edges)
    if m < 4 or r < 2:
        raise ValueError(
            f"Out of theorem domain: m={safe_int_repr(m)}, r={safe_int_repr(r)}"
        )
    d = r + 2
    n = m * h
    q = d - 3
    K = ceil_div(n - 1, d)

    labels: Dict[Tuple[int, int], int] = {}

    def set_edge(u: int, v: int, val: int) -> None:
        e = (u, v) if u < v else (v, u)
        if e in labels:
            raise ValueError(f"Edge {e} assigned twice")
        labels[e] = val

    def set_interface(t1: int, t2: int, vals: Sequence[int]) -> None:
        b1, b2 = t1 * h, t2 * h
        for u in range(h):
            set_edge(b1 + u, b2 + u, vals[u])

    def set_layer_nonmatching(t: int, z_val: int) -> None:
        base = t * h
        for u, v in h_edges:
            if u % 2 == 0 and v == u + 1:
                continue
            set_edge(base + u, base + v, z_val)

    def set_layer_matching(t: int, m_vals: Sequence[int]) -> None:
        base = t * h
        for idx, val in enumerate(m_vals):
            j = 2 * idx
            set_edge(base + j, base + j + 1, val)

    if m % 2 == 0:
        if 2 * K < h + d - 5:
            raise ValueError(
                f"Even condition 2K >= h+d-5 failed: 2K={2 * K}, rhs={h + d - 5}"
            )
        L0 = (m + 2) // 4
        L1 = m // 4
        a = 2 * L0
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

                # Inter-pair interface after pair i (if strictly interior to arm)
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
                match_first: List[int] = []
                match_second: List[int] = []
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
            raise ValueError(
                f"Odd conditions failed for (m={m}, h={h}, d={d}, K={K})"
            )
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

            # Set all interior interfaces along the arm
            for i in range(1, L):
                if i in marked:
                    vals = [c[i] + (u % 2) for u in range(h)]
                else:
                    vals = [c[i]] * h
                set_interface(layers[i - 1], layers[i], vals)

            for i in range(L):
                R = 2 * i + s
                T = R * h - c[i] - c[i + 1]
                zT = min(K, T // q)
                u_res = T - q * zT
                t_layer = layers[i]
                set_layer_nonmatching(t_layer, zT)

                match_vals: List[int] = []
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
    require_int(a, "a")
    require_int(b, "b")
    if a < 3 or b < 1 or 2 * b >= a:
        raise ValueError(
            f"Invalid GP parameters ({safe_int_repr(a)}, {safe_int_repr(b)})"
        )
    _, h, _, edges = build_h_from_witness_id(f"C4_GP_{a}_{b}")
    return h, edges


def make_prism(a: int) -> Tuple[int, Set[Tuple[int, int]]]:
    require_int(a, "a")
    return make_gp(a, 1)


def make_mobius_ladder(a: int) -> Tuple[int, Set[Tuple[int, int]]]:
    """Mobius ladder M_{2a} (a >= 3), cubic on 2a vertices with rung matching {(2j, 2j+1)}."""
    require_int(a, "a")
    if a < 3:
        raise ValueError(f"Mobius ladder requires a >= 3, got {safe_int_repr(a)}")
    h = 2 * a
    edges: Set[Tuple[int, int]] = set()
    ring = [2 * p for p in range(a)] + [2 * p + 1 for p in range(a)]
    for idx in range(h):
        u, v = ring[idx], ring[(idx + 1) % h]
        edges.add((min(u, v), max(u, v)))
    for p in range(a):
        edges.add((2 * p, 2 * p + 1))
    return h, edges


def disjoint_union(
    graphs: Sequence[Tuple[int, Set[Tuple[int, int]]]]
) -> Tuple[int, Set[Tuple[int, int]]]:
    if isinstance(graphs, (str, bytes, bytearray)) or not hasattr(graphs, "__iter__"):
        raise ValueError("graphs must be an iterable of (h, edges) pairs")
    offset = 0
    out: Set[Tuple[int, int]] = set()
    for item in graphs:
        if type(item) is not tuple or len(item) != 2:
            raise ValueError("Each graph in disjoint_union must be a (h, edges) 2-tuple")
        h, edges = item
        require_int(h, "h")
        if h < 1:
            raise ValueError(f"Component order must be >= 1, got {safe_int_repr(h)}")
        for u, v in _validate_edge_collection(edges, "component edges"):
            if u == v or not (0 <= u < h and 0 <= v < h):
                raise ValueError(f"Invalid component edge ({u}, {v})")
            a, b = (u + offset, v + offset) if u < v else (v + offset, u + offset)
            out.add((a, b))
        offset += h
    return offset, out


def make_cubic_from_2factor(
    cycle_lengths: Sequence[int],
) -> Tuple[int, Set[Tuple[int, int]]]:
    """
    Build a simple cubic graph whose complement of the canonical matching M = {(2j, 2j+1)}
    is a disjoint union of cycles of the specified lengths (all >= 3, sum even).
    """
    if isinstance(cycle_lengths, (str, bytes, bytearray)) or not hasattr(
        cycle_lengths, "__iter__"
    ):
        raise ValueError("cycle_lengths must be an iterable of exact ints")
    lengths: List[int] = []
    for L in cycle_lengths:
        require_int(L, "cycle length")
        if L < 3:
            raise ValueError(f"Cycle length must be >= 3, got {safe_int_repr(L)}")
        lengths.append(L)
    h = sum(lengths)
    if h < 6 or h % 2 != 0:
        raise ValueError(f"Total 2-factor order must be even and >= 6, got {h}")
    half = h // 2
    raw_cycle_edges: List[Tuple[int, int]] = []
    pos = 0
    for L in lengths:
        for i in range(L):
            raw_cycle_edges.append((pos + i, pos + (i + 1) % L))
        pos += L
    raw_set = {(min(u, v), max(u, v)) for u, v in raw_cycle_edges}
    pairs = [(i, i + half) for i in range(half)]
    if all((min(u, v), max(u, v)) not in raw_set for u, v in pairs):
        remap: Dict[int, int] = {}
        for idx, (u, v) in enumerate(pairs):
            remap[u] = 2 * idx
            remap[v] = 2 * idx + 1
        edges = {(min(remap[u], remap[v]), max(remap[u], remap[v])) for u, v in raw_set}
        for j in range(0, h, 2):
            edges.add((j, j + 1))
        return h, edges
    raise ValueError(f"Could not construct 2-factor cubic graph for {lengths}")


def make_bridged_cubic_10() -> Tuple[int, Set[Tuple[int, int]]]:
    """
    1-bridge cubic graph on h = 10 vertices with a perfect matching:
    Two copies of (K_4 minus one edge, subdivided by one vertex = 5 vertices each)
    joined by a bridge.
    """
    raw_edges = [
        (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (0, 4), (1, 4),
        (4, 5),
        (6, 8), (6, 9), (7, 8), (7, 9), (8, 9), (6, 5), (7, 5),
    ]
    pairs = [(4, 5), (0, 2), (1, 3), (6, 8), (7, 9)]
    remap: Dict[int, int] = {}
    for idx, (u, v) in enumerate(pairs):
        remap[u] = 2 * idx
        remap[v] = 2 * idx + 1
    edges = {(min(remap[u], remap[v]), max(remap[u], remap[v])) for u, v in raw_edges}
    return 10, edges


def make_bridged_cubic_16() -> Tuple[int, Set[Tuple[int, int]]]:
    """
    2-bridge cubic graph on h = 16 vertices (4 | h, so valid for odd m too)
    with a perfect matching.
    """
    raw_edges = [
        (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (0, 4), (1, 4),
        (4, 5),
        (5, 6), (5, 7), (6, 7), (6, 8), (7, 9), (8, 9), (8, 10), (9, 10),
        (10, 11),
        (12, 14), (12, 15), (13, 14), (13, 15), (14, 15), (12, 11), (13, 11),
    ]
    pairs = [(0, 2), (1, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 14), (13, 15)]
    remap: Dict[int, int] = {}
    for idx, (u, v) in enumerate(pairs):
        remap[u] = 2 * idx
        remap[v] = 2 * idx + 1
    edges = {(min(remap[u], remap[v]), max(remap[u], remap[v])) for u, v in raw_edges}
    return 16, edges


def make_cycle_r2(h: int) -> Tuple[int, Set[Tuple[int, int]]]:
    """Even cycle C_h (r=2) with canonical matching {(2j, 2j+1)}."""
    require_int(h, "h")
    if h < 4 or h % 2 != 0:
        raise ValueError(f"Even cycle requires even h >= 4, got {safe_int_repr(h)}")
    edges = {(min(i, (i + 1) % h), max(i, (i + 1) % h)) for i in range(h)}
    return h, edges


def make_hypercube(dim: int) -> Tuple[int, Set[Tuple[int, int]]]:
    """Hypercube Q_dim (dim >= 2) with canonical matching {(2j, 2j+1)} along bit 0."""
    require_int(dim, "dim")
    if dim < 2 or dim > 16:
        raise ValueError(f"Hypercube dimension out of range [2, 16]: {safe_int_repr(dim)}")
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
            if label == "Q3=GP(4,1)" and m == 4:
                if cap != 8:
                    raise ValueError(f"Expected ms=s=8 for Q_5, got {cap}")

    for m in (4, 6, 7, 8, 9, 10):
        for h in (4, 6, 8, 12):
            if m % 2 == 1 and h % 4 != 0:
                continue
            _, h_edges = make_cycle_r2(h)
            cap, weighted = construct_proof_labeling(m, h, 2, h_edges)
            expected = build_cartesian_with_cycle(m, h, h_edges)
            verify_labeling_edges(m * h, 4, expected, weighted, cap)
            require(cap == ceil_div(m * h + 3, 4), "Torus cap formula mismatch")
            tested += 1

    for dim, expected_s in ((4, 5), (5, 8), (6, 12)):
        h, h_edges = make_hypercube(dim - 2)
        r = dim - 2
        cap, weighted = construct_proof_labeling(4, h, r, h_edges)
        expected = build_cartesian_with_cycle(4, h, h_edges)
        verify_labeling_edges(4 * h, r + 2, expected, weighted, cap)
        if cap != expected_s:
            raise ValueError(f"Q_{dim} expected {expected_s}, got {cap}")
        tested += 1

    for m, _name, (h, r, h_edges) in [
        (4, "K6", (6, 5, {(u, v) for u, v in itertools.combinations(range(6), 2)})),
        (
            4,
            "K5,5",
            (10, 5, {(min(u, v), max(u, v)) for u in range(0, 10, 2) for v in range(1, 10, 2)}),
        ),
        (
            9,
            "K6,6",
            (12, 6, {(min(u, v), max(u, v)) for u in range(0, 12, 2) for v in range(1, 12, 2)}),
        ),
    ]:
        K = ceil_div(m * h - 1, r + 2)
        if m % 2 == 0:
            require(2 * K == h + (r + 2) - 5, "Even tight boundary equality mismatch")
        else:
            require(K == h + (r + 2) - 6, "Odd tight boundary equality mismatch")
        cap, weighted = construct_proof_labeling(m, h, r, h_edges)
        expected = build_cartesian_with_cycle(m, h, h_edges)
        verify_labeling_edges(m * h, r + 2, expected, weighted, cap)
        tested += 1

    if even_mod5 != {0, 1, 2, 3, 4}:
        raise ValueError(f"Incomplete even N mod 5: {sorted(even_mod5)}")
    if odd_mod5 != {0, 1, 2, 3, 4}:
        raise ValueError(f"Incomplete odd N mod 5: {sorted(odd_mod5)}")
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
    require_int(m, "m")
    require_int(h, "h")
    require_int(d, "d")
    if m < 4 or h < 4 or h % 2 != 0 or d < 4 or d > h + 1:
        raise ValueError(
            f"Out-of-domain scalar parameters: m={safe_int_repr(m)}, "
            f"h={safe_int_repr(h)}, d={safe_int_repr(d)}"
        )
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
                    if not (
                        0 <= x <= K - 1
                        and 0 <= u_res + j - x <= K
                        and 0 <= v_res + j - x <= K
                    ):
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
    admitted_general = 0
    for m in range(4, 41):
        for h in range(4, 41, 2):
            for d in range(4, h + 2):
                K = ceil_div(m * h - 1, d)
                if m % 2 == 0:
                    ok = 2 * K >= h + d - 5
                else:
                    ok = h % 4 == 0 and K >= h + d - 6 and (m >= 7 or d >= 5)
                if ok:
                    if not check_scalar_constraints(m, h, d):
                        raise ValueError(
                            f"Scalar constraint failure at m={m}, h={h}, d={d}"
                        )
                    admitted_general += 1

    if admitted_general != 7250:
        raise ValueError(f"Expected 7,250 admitted scalar cases, got {admitted_general}")

    cubic_cases = 0
    for m in range(4, 121):
        for h in range(4, 101, 2):
            if (m * h) % 4 != 0:
                continue
            if not check_scalar_constraints(m, h, 5):
                raise ValueError(f"Cubic scalar failure at m={m}, h={h}")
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
            raise ValueError(
                f"{label}: expected {expected_substr!r}, got {exc!r}"
            ) from exc
        return
    raise ValueError(f"{label}: unexpectedly accepted!")


def verify_negative_controls(
    repo_root: pathlib.Path = ROOT,
    bytes_cache: Optional[Dict[str, bytes]] = None,
) -> None:
    witness_dir = repo_root / "witnesses"
    _, n_pet, k_pet, edges_pet = parse_witness_file(
        witness_dir / "C4_GP_5_2.txt",
        bytes_cache=bytes_cache,
        cache_key="witnesses/C4_GP_5_2.txt",
    )
    m, h, r, h_edges_pet = build_h_from_witness_id("C4_GP_5_2")
    exp_pet = build_cartesian_with_cycle(m, h, h_edges_pet)

    _, n_k4, k_k4, edges_k4 = parse_witness_file(
        witness_dir / "C4_K_2_0.txt",
        bytes_cache=bytes_cache,
        cache_key="witnesses/C4_K_2_0.txt",
    )
    m, h, r, h_edges_k4 = build_h_from_witness_id("C4_K_2_0")
    exp_k4 = build_cartesian_with_cycle(m, h, h_edges_k4)

    _, n_gp8, k_gp8, edges_gp8 = parse_witness_file(
        witness_dir / "C5_GP_8_3.txt",
        bytes_cache=bytes_cache,
        cache_key="witnesses/C5_GP_8_3.txt",
    )
    m, h, r, h_edges_gp8 = build_h_from_witness_id("C5_GP_8_3")
    exp_gp8 = build_cartesian_with_cycle(m, h, h_edges_gp8)

    _, n_gp8_7, k_gp8_7, edges_gp8_7 = parse_witness_file(
        witness_dir / "C7_GP_8_3.txt",
        bytes_cache=bytes_cache,
        cache_key="witnesses/C7_GP_8_3.txt",
    )
    m, h, r, h_edges_gp8_7 = build_h_from_witness_id("C7_GP_8_3")
    exp_gp8_7 = build_cartesian_with_cycle(m, h, h_edges_gp8_7)

    # NC1: Duplicate ordinary vertex weight (+1 in-range edit on C4_GP_5_2)
    mut1 = list(edges_pet)
    idx_inc = next(i for i, (_, _, w) in enumerate(mut1) if w < k_pet)
    u, v, w = mut1[idx_inc]
    mut1[idx_inc] = (u, v, w + 1)
    expect_reject(
        lambda: verify_labeling_edges(n_pet, 5, exp_pet, mut1, k_pet),
        "ordinary_collision",
        "NC1",
    )

    # NC2: Duplicate ordinary vertex weight (-1 in-range edit on C4_GP_5_2)
    mut2 = list(edges_pet)
    idx_dec = next(i for i, (_, _, w) in enumerate(mut2) if w > 1)
    u, v, w = mut2[idx_dec]
    mut2[idx_dec] = (u, v, w - 1)
    expect_reject(
        lambda: verify_labeling_edges(n_pet, 5, exp_pet, mut2, k_pet),
        "ordinary_collision",
        "NC2",
    )

    # NC3: C_8 control (Baca et al. 2020 Thm 2.6) - positive passes, corrupt fails mod 8 ONLY
    c8_exp = {
        (i, (i + 1) % 8) if i < (i + 1) % 8 else ((i + 1) % 8, i) for i in range(8)
    }
    c8_good = [
        (0, 1, 5), (1, 2, 4), (2, 3, 4), (3, 4, 3),
        (4, 5, 2), (5, 6, 2), (6, 7, 1), (7, 0, 1),
    ]
    verify_labeling_edges(8, 2, c8_exp, c8_good, 5)
    c8_bad = [
        (0, 1, 5), (1, 2, 5), (2, 3, 4), (3, 4, 3),
        (4, 5, 2), (5, 6, 2), (6, 7, 1), (7, 0, 1),
    ]
    expect_reject(
        lambda: verify_labeling_edges(8, 2, c8_exp, c8_bad, 5),
        "modular_collision",
        "NC3",
    )

    # NC4: In-cap mod-N collision WITHOUT a Z collision on C7_GP_8_3 (N=112, cap=24)
    mut4 = list(edges_gp8_7)
    found_edge = False
    for i, (u, v, w) in enumerate(mut4):
        if (min(u, v), max(u, v)) == (48, 49):
            mut4[i] = (u, v, 22)
            found_edge = True
            break
    require(found_edge, "NC4: target edge (48, 49) missing in C7_GP_8_3")
    expect_reject(
        lambda: verify_labeling_edges(
            n_gp8_7, 5, exp_gp8_7, mut4, k_gp8_7, require_consecutive=False
        ),
        "modular_collision",
        "NC4",
    )

    # NC5: Out-of-range edge weight > K_opt
    mut5 = list(edges_pet)
    u, v, _ = mut5[0]
    mut5[0] = (u, v, k_pet + 1)
    expect_reject(
        lambda: verify_labeling_edges(n_pet, 5, exp_pet, mut5, k_pet),
        "weight_out_of_range",
        "NC5",
    )

    # NC6: Edge weight 0 (< 1)
    mut6 = list(edges_pet)
    u, v, _ = mut6[0]
    mut6[0] = (u, v, 0)
    expect_reject(
        lambda: verify_labeling_edges(n_pet, 5, exp_pet, mut6, k_pet),
        "weight_out_of_range",
        "NC6",
    )

    # NC7: Missing edge
    mut7 = list(edges_k4[:-1])
    expect_reject(
        lambda: verify_labeling_edges(n_k4, 5, exp_k4, mut7, k_k4),
        "missing_edges",
        "NC7",
    )

    # NC8: Duplicate edge
    mut8 = list(edges_k4[:-1]) + [edges_k4[0]]
    expect_reject(
        lambda: verify_labeling_edges(n_k4, 5, exp_k4, mut8, k_k4),
        "duplicate_edge",
        "NC8",
    )

    # NC9: Self-loop injection
    mut9 = list(edges_k4) + [(0, 0, 1)]
    expect_reject(
        lambda: verify_labeling_edges(n_k4, 5, exp_k4, mut9, k_k4),
        "self_loop",
        "NC9",
    )

    # NC10: Suboptimal cap (cap = K_opt + 1)
    expect_reject(
        lambda: verify_labeling_edges(n_k4, 5, exp_k4, edges_k4, k_k4 + 1),
        "cap_not_optimal",
        "NC10",
    )

    # NC11: Non-cubic / non-regular graph rejected
    non_cubic_h = {(0, 1), (2, 3), (0, 2), (1, 3), (0, 3)}
    expect_reject(
        lambda: construct_proof_labeling(4, 4, 3, non_cubic_h),
        "not 3-regular",
        "NC11",
    )

    # NC12: Parity obstruction N = 2 (mod 4) (impossible for ms)
    for m_odd in (3, 5, 7, 9, 101):
        n_odd = 10 * m_odd
        require(n_odd % 4 == 2, "NC12: expected N = 2 mod 4")
        require(((n_odd * (n_odd - 1)) // 2) % 2 == 1, "NC12: parity sum check failed")
    c6_mod_hits = 0
    for ws in itertools.product(range(1, 6), repeat=6):
        sums = [(ws[i] + ws[(i + 1) % 6]) % 6 for i in range(6)]
        if len(set(sums)) == 6:
            c6_mod_hits += 1
    if c6_mod_hits != 0:
        raise ValueError(f"Impossible: found {c6_mod_hits} modular labelings of C_6")

    # NC13: Excluded parameter boundary (m=5, h=12, d=4) fails odd-length bound
    require(
        not check_scalar_constraints(5, 12, 4),
        "NC13: (5,12,4) must fail odd-length constraints",
    )

    # NC14: K_{1,3} counterexample (Baca et al. 2020): 4 | N yet s(K_{1,3}) = 3 < 4 = ms(K_{1,3})
    k13_ord_at_3 = 0
    k13_mod_at_3 = 0
    for a, b, c in itertools.product(range(1, 4), repeat=3):
        sums = [a, b, c, a + b + c]
        if len(set(sums)) == 4:
            k13_ord_at_3 += 1
        if len({x % 4 for x in sums}) == 4:
            k13_mod_at_3 += 1
    require(
        k13_ord_at_3 > 0 and k13_mod_at_3 == 0,
        "NC14: K_{1,3} must have s=3 and ms>3",
    )
    k13_sums_4 = [1, 2, 4, 1 + 2 + 4]
    require({x % 4 for x in k13_sums_4} == {0, 1, 2, 3}, "NC14: ms(K_{1,3})=4 check failed")

    # Exhaustive single-edge +/-1 perturbations on C4_GP_5_2 (200) and C5_GP_8_3 (400) = 600 total
    perturb_rejected = 0
    for n_cur, k_cur, exp_cur, base_edges in (
        (n_pet, k_pet, exp_pet, edges_pet),
        (n_gp8, k_gp8, exp_gp8, edges_gp8),
    ):
        swapped = [(v, u, w) for (u, v, w) in reversed(base_edges)]
        verify_labeling_edges(n_cur, 5, exp_cur, swapped, k_cur)
        for i in range(len(base_edges)):
            u, v, w = base_edges[i]
            for delta in (-1, 1):
                mut = list(base_edges)
                mut[i] = (u, v, w + delta)
                try:
                    verify_labeling_edges(
                        n_cur, 5, exp_cur, mut, k_cur, require_consecutive=False
                    )
                except ValueError:
                    perturb_rejected += 1
                else:
                    raise ValueError(
                        f"Perturbation ({u},{v}) {delta:+d} unexpectedly passed"
                    )

    if perturb_rejected != 600:
        raise ValueError(f"Expected 600 rejected perturbations, got {perturb_rejected}")
    print(
        "[PASS] Part 4 (Hostile Negative Controls): 14/14 controls verified "
        "(incl. K_{1,3} s=3 < ms=4, N=2 mod 4 parity, mod-N without Z collision) | "
        "600/600 +/-1 perturbations rejected | order/endpoint invariance PASS"
    )


# ---------------------------------------------------------------------------
# Part 5: CSV Ledger Structure Audit
# ---------------------------------------------------------------------------


_EXPECTED_LEDGER_HEADER: List[str] = [
    "type",
    "parameters",
    "N",
    "d",
    "k",
    "prior comparator or record",
    "outcome",
    "status",
]


def verify_ledger(
    repo_root: pathlib.Path = ROOT,
    bytes_cache: Optional[Dict[str, bytes]] = None,
) -> int:
    raw = read_regular_file_bytes(
        repo_root / "data" / "dead_end_ledger.csv",
        cache=bytes_cache,
        cache_key="data/dead_end_ledger.csv",
    )
    text = decode_utf8_lf_strict(
        raw, label="data/dead_end_ledger.csv", allow_tab=False, require_trailing_lf=True
    )
    lines = split_lf_lines(text, require_trailing_lf=True)
    require(len(lines) >= 2, "Ledger CSV must contain header and rows")

    reader = csv.reader(lines, strict=True)
    try:
        header = next(reader)
    except (StopIteration, csv.Error) as exc:
        raise ValueError(f"Malformed ledger CSV header: {exc}") from exc
    if header != _EXPECTED_LEDGER_HEADER:
        raise ValueError(f"Unexpected ledger header: {header!r}")

    product_names: List[str] = []
    row_count = 0
    try:
        for row in reader:
            if len(row) != 8:
                raise ValueError(
                    f"Non-uniform ledger row at line {row_count + 2}: {len(row)} cols"
                )
            row_count += 1
            if row[0] == "product":
                product_names.append(row[1])
    except csv.Error as exc:
        raise ValueError(f"Malformed ledger CSV quoting/syntax at row {row_count + 2}: {exc}") from exc

    witness_names = sorted(
        fname[:-4]
        for fname in os.listdir(str(repo_root / "witnesses"))
        if _WITNESS_FILENAME_RE.fullmatch(fname) is not None
    )
    if sorted(product_names) != witness_names:
        raise ValueError("Ledger product rows do not match archived witnesses/")
    if row_count != 77701:
        raise ValueError(f"Unexpected ledger row count: {row_count}")
    print(
        f"[PASS] Part 5 (Ledger CSV Audit): {row_count:,} data rows, uniform 8 columns, "
        f"41/41 product rows matched witnesses/"
    )
    return row_count


# ---------------------------------------------------------------------------
# Part 6: Release Integrity (Post-Semantic, Single-Read bytes_cache)
# ---------------------------------------------------------------------------


def verify_release_integrity(
    repo_root: pathlib.Path = ROOT,
    bytes_cache: Optional[Dict[str, bytes]] = None,
) -> None:
    cache = {} if bytes_cache is None else bytes_cache

    # 1. Fail-closed zero-exclusion recursive inventory scan + strict .git validation.
    scan_repository_inventory(repo_root, expected_files=EXPECTED_TRACKED_FILES, allow_git_dir=True)

    # 2. Sorted LF-only SHA256SUMS covering every tracked file except SHA256SUMS.
    verified_sums = verify_sha256sums(
        repo_root, expected_files=EXPECTED_TRACKED_FILES, bytes_cache=cache
    )

    # 3. Pinned immutable release digests (all 48 immutable release files).
    verify_immutable_digests(
        repo_root, bytes_cache=cache, pinned_digests=IMMUTABLE_RELEASE_SHA256
    )

    # 4. Closed-schema .zenodo.json + ISO 7064 MOD 11-2 ORCID checksum.
    zenodo_raw = read_regular_file_bytes(
        repo_root / ".zenodo.json", cache=cache, cache_key=".zenodo.json"
    )
    zenodo_meta = validate_zenodo_metadata(zenodo_raw, expected_version=RELEASE_VERSION)

    # 5. Full PNG structural + CRC + zlib + scanline + palette-bounds + Pillow validation.
    png_raw = read_regular_file_bytes(
        repo_root / "figures" / "diagnostic.png",
        cache=cache,
        cache_key="figures/diagnostic.png",
    )
    png_info = validate_png_bytes(
        png_raw,
        expected_size=(2400, 1430),
        expected_mode="RGB",
        require_pillow=True,
    )

    print(
        f"[PASS] Part 6 (Release Integrity): {len(verified_sums)}/{len(EXPECTED_TRACKED_FILES)} "
        f"SHA256SUMS verified | {len(IMMUTABLE_RELEASE_SHA256)} immutable digests pinned | "
        f".zenodo.json {zenodo_meta['version']} + ORCID verified | "
        f"diagnostic.png {png_info['width']}x{png_info['height']} {png_info['mode']} verified"
    )


def verify_repository(repo_root: pathlib.Path = ROOT) -> int:
    """Run semantic-first verification followed by release integrity checks."""
    resolved_root = resolve_posix_path_strict(str(repo_root), expect="directory")
    bytes_cache: Dict[str, bytes] = {}
    print("=== Clean-Room Verification: Modular Irregularity Strength of C_m [] H ===")
    verify_archived_witnesses(resolved_root, bytes_cache=bytes_cache)
    verify_clean_room_replay()
    verify_scalar_sweeps()
    verify_negative_controls(resolved_root, bytes_cache=bytes_cache)
    verify_ledger(resolved_root, bytes_cache=bytes_cache)
    verify_release_integrity(resolved_root, bytes_cache=bytes_cache)
    print("=== ALL VERIFICATION CHECKS PASSED 100% ===")
    return 0


# ---------------------------------------------------------------------------
# Built-In Hardening Self-Test (--selftest)
# ---------------------------------------------------------------------------


def _build_minimal_indexed_png(palette_rgb: bytes, pixel_indices: bytes) -> bytes:
    """Construct a valid 1-row indexed PNG (or out-of-bounds palette test PNG)."""
    def _chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    width = len(pixel_indices)
    ihdr = struct.pack(">IIBBBBB", width, 1, 8, 3, 0, 0, 0)
    scanline = b"\x00" + pixel_indices
    idat = zlib.compress(scanline)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"PLTE", palette_rgb)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def _audit_source_hygiene(repo_root: pathlib.Path) -> None:
    """Verify zero ast.Assert, zero __debug__, zero .splitlines(), zero em/en dashes."""
    py_files = [
        repo_root / "verification" / "release_guard.py",
        repo_root / "verification" / "verify_all.py",
        repo_root / "figures" / "generate_figure.py",
    ]
    for p in py_files:
        raw = read_regular_file_bytes(p)
        src = decode_utf8_lf_strict(raw, label=str(p), require_trailing_lf=True)
        require("\u2014" not in src and "\u2013" not in src, f"Forbidden dash in {p}")
        tree = ast.parse(src, filename=str(p))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                raise ValueError(f"Forbidden ast.Assert in {p}:{node.lineno}")
            if isinstance(node, ast.Name) and node.id == "__debug__":
                raise ValueError(f"Forbidden __debug__ in {p}:{node.lineno}")
            if isinstance(node, ast.Attribute) and node.attr == "splitlines":
                raise ValueError(f"Forbidden .splitlines() in {p}:{node.lineno}")


def run_selftest(repo_root: pathlib.Path = ROOT) -> int:
    """Execute self-contained hardening self-tests without leaving any artifacts."""
    resolved_root = resolve_posix_path_strict(str(repo_root), expect="directory")
    _audit_source_hygiene(resolved_root)

    # 1. Always-on require and strict exact-int API guards (bool rejected).
    expect_reject(lambda: require(False, "boom"), "boom", "selftest-require")
    expect_reject(lambda: ceil_div(True, 2), "exact int", "selftest-bool-ceil")
    expect_reject(lambda: k_opt(16, True), "exact int", "selftest-bool-kopt")
    expect_reject(
        lambda: build_cartesian_with_cycle(True, 4, {(0, 1)}),
        "exact int",
        "selftest-bool-cart",
    )
    expect_reject(
        lambda: verify_h_regular_matched(4, True, {(0, 1)}),
        "exact int",
        "selftest-bool-hreg",
    )
    c4_edges = {(0, 1), (1, 2), (2, 3), (0, 3)}
    expect_reject(
        lambda: verify_labeling_edges(
            4, 2, c4_edges, [(0, 1, True), (1, 2, 1), (2, 3, 2), (0, 3, 3)], 3
        ),
        "exact int",
        "selftest-bool-w",
    )
    expect_reject(
        lambda: verify_labeling_edges(
            4, 2, {(0, True), (1, 2), (2, 3), (0, 3)}, [(0, 1, 1)], 3
        ),
        "exact int",
        "selftest-bool-exp-edge",
    )
    expect_reject(
        lambda: check_scalar_constraints(True, 4, 5),
        "exact int",
        "selftest-bool-scalar",
    )
    expect_reject(
        lambda: make_gp(True, 1),
        "exact int",
        "selftest-bool-gp",
    )

    # 2. Trailing-LF regex anchoring (\A...\Z + .fullmatch).
    expect_reject(
        lambda: build_h_from_witness_id("C4_GP_5_2\n"),
        "Malformed product graph ID",
        "selftest-trailing-lf-id",
    )
    expect_reject(
        lambda: validate_orcid_iso7064("0009-0002-3379-4540\n"),
        "Malformed ASCII ORCID",
        "selftest-trailing-lf-orcid",
    )
    expect_reject(
        lambda: validate_orcid_iso7064("0009-0002-3379-4541"),
        "checksum mismatch",
        "selftest-bad-orcid",
    )
    validate_orcid_iso7064("0009-0002-3379-4540")

    # 3. Strict hooked JSON parser & dumps_json_strict.
    for bad_json, substr in [
        ("NaN", "non-finite"),
        ("Infinity", "non-finite"),
        ("-Infinity", "non-finite"),
        ("-0", "negative zero"),
        ("-0.0", "negative zero"),
        ("1e400", "overflow"),
        ("1e-400", "underflow"),
        ('{"a": 1, "a": 2}', "Duplicate JSON"),
        ('"hello\\u0000world"', "control character"),
        ('"\\ud800"', "surrogate"),
    ]:
        expect_reject(
            lambda s=bad_json: parse_json_strict(s), substr, f"selftest-json-{bad_json}"
        )
    expect_reject(
        lambda: dumps_json_strict({"x": float("nan")}),
        "Out of range float",
        "selftest-dumps-nan",
    )

    # 4. PNG structural + CRC + zlib + scanline + palette-bounds checks.
    good_idx_png = _build_minimal_indexed_png(b"\xff\x00\x00\x00\xff\x00", b"\x00\x01")
    validate_png_bytes(good_idx_png, expected_size=(2, 1), require_pillow=True)
    bad_pal_png = _build_minimal_indexed_png(b"\xff\x00\x00\x00\xff\x00", b"\x00\x02")
    expect_reject(
        lambda: validate_png_bytes(bad_pal_png, require_pillow=True),
        "palette index",
        "selftest-png-palette-oob",
    )
    expect_reject(
        lambda: validate_png_bytes(good_idx_png + b"extra", require_pillow=True),
        "Truncated PNG",
        "selftest-png-trailing",
    )
    corrupt_crc = bytearray(good_idx_png)
    corrupt_crc[-1] ^= 0xFF
    expect_reject(
        lambda: validate_png_bytes(bytes(corrupt_crc), require_pillow=True),
        "CRC32 mismatch",
        "selftest-png-crc",
    )

    # 5. Git ref validation.
    _validate_git_ref_name("refs/heads/main")
    for bad_ref in (
        "refs/heads/invalid.",
        "refs/heads/foo.lock",
        "refs/heads/a..b",
        "refs/heads/.hidden",
        "refs/heads/main\n",
    ):
        expect_reject(
            lambda r=bad_ref: _validate_git_ref_name(r), "", f"selftest-gitref-{bad_ref}"
        )

    # 6. Raw-component path resolver & non-blocking FIFO check in temp dir.
    with tempfile.TemporaryDirectory(prefix="verify_selftest_") as tmpdir:
        tmp = pathlib.Path(tmpdir)
        reg = tmp / "sample.txt"
        reg.write_bytes(b"hello\n")
        fifo = tmp / "pipe.fifo"
        os.mkfifo(str(fifo))
        sym = tmp / "link.txt"
        os.symlink(str(reg), str(sym))
        symdir = tmp / "linkdir"
        subdir = tmp / "sub"
        subdir.mkdir()
        (subdir / "inner.txt").write_bytes(b"ok\n")
        os.symlink(str(subdir), str(symdir))

        expect_reject(
            lambda: read_regular_file_bytes(str(fifo)),
            "regular file",
            "selftest-fifo",
        )
        expect_reject(
            lambda: resolve_posix_path_strict(str(reg) + "/", expect="regular_file"),
            "must not end with '/'",
            "selftest-trailing-slash",
        )
        expect_reject(
            lambda: resolve_posix_path_strict(str(reg) + "/.", expect="regular_file"),
            "must not end with '.'",
            "selftest-trailing-dot",
        )
        expect_reject(
            lambda: resolve_posix_path_strict(
                str(reg) + "/../sample.txt", expect="regular_file"
            ),
            "Non-directory traversal",
            "selftest-file-dotdot",
        )
        expect_reject(
            lambda: resolve_posix_path_strict(
                str(symdir) + "/../sample.txt", expect="regular_file"
            ),
            "Symlink component",
            "selftest-sym-dotdot",
        )
        expect_reject(
            lambda: read_regular_file_bytes(str(sym)),
            "Symlink",
            "selftest-symlink",
        )

        # Ledger CSV header and strict quoting regression checks.
        bad_hdr_root = tmp / "bad_hdr_repo"
        (bad_hdr_root / "data").mkdir(parents=True)
        (bad_hdr_root / "witnesses").mkdir()
        (bad_hdr_root / "data" / "dead_end_ledger.csv").write_bytes(
            b"wrong,parameters,N,d,k,prior comparator or record,outcome,status\n"
            b"control,C8,8,2,5,ms=5,PASS,known\n"
        )
        expect_reject(
            lambda: verify_ledger(bad_hdr_root),
            "Unexpected ledger header",
            "selftest-ledger-bad-header",
        )

        bad_csv_root = tmp / "bad_csv_repo"
        (bad_csv_root / "data").mkdir(parents=True)
        (bad_csv_root / "witnesses").mkdir()
        (bad_csv_root / "data" / "dead_end_ledger.csv").write_bytes(
            b"type,parameters,N,d,k,prior comparator or record,outcome,status\n"
            b'control,"C8"x,8,2,5,ms=5,PASS,known\n'
        )
        expect_reject(
            lambda: verify_ledger(bad_csv_root),
            "Malformed ledger CSV",
            "selftest-ledger-bad-quoting",
        )

    # 7. Subprocess flag propagation check.
    cmd = python_subprocess_cmd(["-c", "pass"])
    require("-B" in cmd, "python_subprocess_cmd must include -B")
    if sys.flags.optimize >= 2:
        require("-OO" in cmd, "python_subprocess_cmd must propagate -OO")
    elif sys.flags.optimize == 1:
        require("-O" in cmd, "python_subprocess_cmd must propagate -O")

    print(
        f"[PASS] verify_all.py --selftest: all runtime guards, AST hygiene, JSON/ORCID/PNG/git/path/FIFO checks passed (optimize={sys.flags.optimize})"
    )
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Clean-room mathematical and release-integrity verifier."
    )
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="Run built-in hardening self-tests and exit.",
    )
    parser.add_argument(
        "--repo-root",
        type=str,
        default=None,
        help="Optional repository root directory to verify (raw POSIX path).",
    )
    args = parser.parse_args(argv)

    repo_root = (
        ROOT
        if args.repo_root is None
        else resolve_posix_path_strict(args.repo_root, expect="directory")
    )

    if args.selftest:
        return run_selftest(repo_root)
    return verify_repository(repo_root)


if __name__ == "__main__":
    sys.exit(main())
