#!/usr/bin/env python3
"""
Generate figures/diagnostic.png directly from the verified witness
witnesses/C5_GP_8_3.txt. Uses Pillow (PIL) and Arial or DejaVu Sans.

Supports:
  --check-only        Verify witness mathematically, render in memory, validate PNG.
  --selftest          Run self-contained hardening tests in a temporary directory.
  --output-dir DIR    Write diagnostic.png atomically into DIR.
  -o, --output PATH   Write PNG atomically to PATH.
  --witness PATH      Optional witness file (verified mathematically before render).
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import io
import os
import pathlib
import tempfile
from typing import Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_VERIF_DIR = _ROOT / "verification"
if str(_VERIF_DIR) not in sys.path:
    sys.path.insert(0, str(_VERIF_DIR))

from release_guard import (
    CANONICAL_FIGURE_REL,
    CANONICAL_FIGURE_SHA256,
    BoundOutputTarget,
    _is_git_component,
    preflight_bind_output_target,
    publish_bytes_atomic,
    read_regular_file_bytes,
    require,
    require_bool,
    require_int,
    require_str,
    resolve_posix_path_strict,
    validate_png_bytes,
)
from verify_all import (
    build_cartesian_with_cycle,
    build_h_from_witness_id,
    parse_witness_file,
    verify_labeling_edges,
)

ROOT = _ROOT
EXPECTED_WIDTH = 2400
EXPECTED_HEIGHT = 1430


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    require_int(size, "size")
    require_bool(bold, "bold")
    if size <= 0:
        raise ValueError("Font size must be positive")
    candidates = [
        f"/System/Library/Fonts/Supplemental/Arial{' Bold' if bold else ''}.ttf",
        f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf",
        f"DejaVuSans{'-Bold' if bold else ''}.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    raise ValueError("Arial or DejaVu Sans font required to render diagnostic.png")


def draw_text_with_square(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    size: int,
    color: str,
    bold: bool = False,
    anchor_x: str = "l",
) -> None:
    """
    Render text where every Unicode square symbol '□' (U+25A1) is drawn as a crisp,
    optically aligned vector square matching the font cap height and weight.
    """
    require_int(x, "x")
    require_int(y, "y")
    require_str(text, "text")
    require_int(size, "size")
    require_str(color, "color")
    require_bool(bold, "bold")
    require_str(anchor_x, "anchor_x")
    if anchor_x not in ("l", "m", "r"):
        raise ValueError(f"Unsupported anchor_x: {anchor_x!r}")

    fnt = load_font(size, bold)
    parts = text.split("\u25a1")
    box_size = int(round(size * 0.56))
    box_stroke = max(2, int(round(size * (0.095 if bold else 0.075))))
    pad = int(round(size * 0.12))

    widths = [draw.textlength(p, font=fnt) for p in parts]
    total_w = sum(widths) + (len(parts) - 1) * (box_size + 2 * pad)

    if anchor_x == "r":
        cur_x = x - total_w
    elif anchor_x == "m":
        cur_x = x - total_w / 2.0
    else:
        cur_x = float(x)

    for idx, part in enumerate(parts):
        if part:
            draw.text((cur_x, y), part, fill=color, font=fnt, anchor="lm")
            cur_x += widths[idx]
        if idx < len(parts) - 1:
            cur_x += pad
            bx0 = int(round(cur_x))
            by0 = int(round(y - box_size / 2.0))
            bx1 = bx0 + box_size
            by1 = by0 + box_size
            draw.rectangle((bx0, by0, bx1, by1), outline=color, width=box_stroke)
            cur_x += box_size + pad


def load_and_verify_diagnostic_witness(
    raw_witness_path: str,
    *,
    bytes_cache: Optional[Dict[str, bytes]] = None,
) -> Tuple[List[int], int]:
    """
    Strictly read and mathematically verify the diagnostic witness file BEFORE
    any rendering or --check-only success reporting.
    """
    require_str(raw_witness_path, "raw_witness_path")
    resolved_witness = resolve_posix_path_strict(
        raw_witness_path, expect="regular_file"
    )
    name, n, k, weighted_edges = parse_witness_file(
        str(resolved_witness), bytes_cache=bytes_cache
    )
    m, h, r, h_edges = build_h_from_witness_id(name)
    if m * h != n:
        raise ValueError(f"Witness order mismatch in {name}: {n} != {m * h}")
    expected = build_cartesian_with_cycle(m, h, h_edges)
    sums = verify_labeling_edges(
        n, r + 2, expected, weighted_edges, k, require_optimal=True, require_consecutive=True
    )
    if name != "C5_GP_8_3" or (m, h, r, n, k) != (5, 16, 3, 80, 17):
        raise ValueError(
            f"Diagnostic figure requires verified C5_GP_8_3 (N=80, k=17), "
            f"got {name} (m={m}, h={h}, r={r}, N={n}, k={k})"
        )
    return sums, k


def render_diagnostic_png_bytes(sums: Sequence[int], k: int) -> bytes:
    """Render diagnostic.png in memory from verified sums and return validated PNG bytes."""
    require_int(k, "k")
    if k != 17:
        raise ValueError(f"Expected k=17 for diagnostic figure, got {k}")
    if isinstance(sums, (str, bytes, bytearray)) or len(sums) != 80:
        raise ValueError("Diagnostic figure requires exactly 80 verified vertex sums")
    for s in sums:
        require_int(s, "vertex sum")
        if not (5 <= s <= 84):
            raise ValueError(f"Vertex sum out of range [5, 84]: {s}")
    if sorted(sums) != list(range(5, 85)):
        raise ValueError("Vertex sums must be consecutive integers 5..84")

    W, H = EXPECTED_WIDTH, EXPECTED_HEIGHT
    im = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(im)

    ink = "#102f48"
    muted = "#456075"
    teal = "#006961"
    rust = "#ad420b"
    rule = "#b9c8d0"
    callout_bg = "#f3f7f9"
    callout_border = "#c9d9e0"

    draw_text_with_square(
        d,
        95,
        76,
        "MODULAR IRREGULARITY STRENGTH   /   CARTESIAN PRODUCT   /   C5 \u25a1 GP(8, 3)",
        35,
        teal,
        bold=True,
    )

    draw_text_with_square(
        d,
        93,
        174,
        "ms(C5 \u25a1 GP(8, 3)) = 17 via 80 consecutive sums",
        74,
        ink,
        bold=True,
    )

    draw_text_with_square(
        d,
        95,
        266,
        "Exact theorem for cubic H with a perfect matching (m >= 4, 4 | N): ms(C_m \u25a1 H) = 1 + ceil((N - 1)/5).",
        40,
        muted,
        bold=False,
    )
    draw_text_with_square(
        d,
        95,
        322,
        "Each cell is one vertex sum in [5, 84] (complete residue system mod 80); columns pair spoke endpoints.",
        38,
        muted,
        bold=False,
    )

    x0 = 335
    cell_w = 122
    header_y = 438
    draw_text_with_square(d, 95, header_y + 6, "Layer", 38, muted, bold=True)
    for j in range(8):
        x = x0 + 2 * cell_w * j
        draw_text_with_square(
            d, x + cell_w, header_y, f"Spoke {j}", 35, muted, bold=True, anchor_x="m"
        )
        d.line(
            (x + 4, header_y + 42, x + 2 * cell_w - 9, header_y + 42),
            fill="#9eb3bd",
            width=4,
        )

    palette = ["#e4f5f1", "#bce5dc", "#8dcfc6", "#377e89", "#184866"]
    arm_labels = ["A", "A", "A", "B", "B"]
    for i in range(5):
        y = 502 + 102 * i
        draw_text_with_square(d, 101, y + 45, str(i), 46, ink, bold=True)
        draw_text_with_square(d, 186, y + 45, arm_labels[i], 36, muted, bold=False)
        for j in range(16):
            v = sums[16 * i + j]
            x = x0 + cell_w * j
            bg = rust if v >= 80 else palette[(v - 5) // 16]
            d.rectangle(
                (x + 3, y, x + cell_w - (10 if j % 2 else 2), y + 90), fill=bg
            )
            fg = ink if v < 53 else "#ffffff"
            draw_text_with_square(
                d, x + cell_w // 2 - 2, y + 46, str(v), 45, fg, bold=True, anchor_x="m"
            )

    d.rectangle((96, 1054, 138, 1096), fill=rust)
    draw_text_with_square(
        d,
        162,
        1075,
        "Sums 80 to 84 wrap to residues 0 to 4 (mod 80); sums 5 to 79 occupy residues 5 to 79 directly.",
        38,
        ink,
        bold=False,
    )

    d.rounded_rectangle(
        (96, 1134, 2294, 1264),
        radius=12,
        fill=callout_bg,
        outline=callout_border,
        width=3,
    )
    draw_text_with_square(
        d,
        128,
        1175,
        "C100 \u25a1 Petersen (N = 1000): exact ms = 201 vs generic bounds (s <= 509, ms <= 1000); Togni (2000) compound bound unread.",
        34,
        ink,
        bold=True,
    )
    draw_text_with_square(
        d,
        128,
        1227,
        "Caveat: No ordinary-s priority claimed (every C_m \u25a1 H is a Togni 2000 compound graph, full text unread; Q5 and tori known).",
        32,
        muted,
        bold=False,
    )

    d.line((96, 1308, 2294, 1308), fill=rule, width=3)
    draw_text_with_square(
        d,
        96,
        1368,
        "Arm A: 3 layers (triple swap). Arm B: 2 layers.",
        36,
        muted,
        bold=False,
    )
    draw_text_with_square(
        d,
        2294,
        1368,
        f"200 edges   /   labels 1 to {k}   /   exact ms = {k}",
        36,
        teal,
        bold=True,
        anchor_x="r",
    )

    buf = io.BytesIO()
    im.save(buf, format="PNG", dpi=(300, 300), optimize=True)
    im.close()
    raw_png = buf.getvalue()
    validate_png_bytes(
        raw_png,
        expected_size=(W, H),
        expected_mode="RGB",
        require_pillow=True,
    )
    return raw_png


def _bind_output_from_cli(
    raw_output: Optional[str],
    raw_output_dir: Optional[str],
    repo_root: pathlib.Path,
) -> BoundOutputTarget:
    """Resolve and preflight-bind raw CLI output path or --output-dir."""
    if raw_output is not None and raw_output_dir is not None:
        raise ValueError("Cannot specify both --output/-o and --output-dir")

    if raw_output_dir is not None:
        require_str(raw_output_dir, "output_dir")
        for comp in raw_output_dir.split("/"):
            if comp and _is_git_component(comp):
                raise ValueError(
                    f"Output directory targeting .git is forbidden: {raw_output_dir!r}"
                )
        resolved_dir = resolve_posix_path_strict(
            raw_output_dir, expect="directory", allow_missing_parents=True
        )
        raw_target = (
            "/diagnostic.png"
            if str(resolved_dir) == "/"
            else str(resolved_dir) + "/diagnostic.png"
        )
    elif raw_output is not None:
        require_str(raw_output, "output")
        raw_target = raw_output
    else:
        raw_target = str(repo_root / "figures" / "diagnostic.png")

    return preflight_bind_output_target(
        raw_target,
        repo_root=repo_root,
        canonical_rel_dir="figures",
        canonical_filename="diagnostic.png",
        allow_missing_parents=True,
    )


def publish_figure_guarded(
    rendered_bytes: bytes,
    bound: BoundOutputTarget,
    *,
    pinned_canonical_sha256: str = CANONICAL_FIGURE_SHA256,
) -> pathlib.Path:
    """
    Validate rendered PNG bytes and enforce canonical immutability before
    atomic dir_fd publication.
    """
    info = validate_png_bytes(
        rendered_bytes,
        expected_size=(EXPECTED_WIDTH, EXPECTED_HEIGHT),
        expected_mode="RGB",
        require_pillow=True,
    )
    if bound.is_canonical:
        rendered_sha = str(info["sha256"])
        if rendered_sha != pinned_canonical_sha256:
            bound.close()
            raise ValueError(
                f"Refusing to overwrite canonical {CANONICAL_FIGURE_REL}: "
                f"rendered PNG SHA-256 ({rendered_sha}) differs from pinned release "
                f"digest ({pinned_canonical_sha256}). Pass --output-dir DIR or "
                f"-o PATH outside the repository to write a regenerated figure."
            )
    return publish_bytes_atomic(bound, rendered_bytes)


def generate_figure(
    *,
    repo_root: pathlib.Path = ROOT,
    raw_witness: Optional[str] = None,
    raw_output: Optional[str] = None,
    raw_output_dir: Optional[str] = None,
    check_only: bool = False,
) -> int:
    """Run full mathematical verification, render, validate PNG, and optionally publish."""
    require_bool(check_only, "check_only")
    resolved_repo = resolve_posix_path_strict(str(repo_root), expect="directory")

    bound: Optional[BoundOutputTarget] = None
    try:
        if (not check_only) or (raw_output is not None) or (raw_output_dir is not None):
            bound = _bind_output_from_cli(raw_output, raw_output_dir, resolved_repo)

        witness_str = (
            str(resolved_repo / "witnesses" / "C5_GP_8_3.txt")
            if raw_witness is None
            else raw_witness
        )
        sums, k = load_and_verify_diagnostic_witness(witness_str)
        rendered_bytes = render_diagnostic_png_bytes(sums, k)
        rendered_sha = hashlib.sha256(rendered_bytes).hexdigest()

        if check_only:
            if raw_witness is None:
                shipped_raw = read_regular_file_bytes(
                    resolved_repo / "figures" / "diagnostic.png"
                )
                shipped_info = validate_png_bytes(
                    shipped_raw,
                    expected_size=(EXPECTED_WIDTH, EXPECTED_HEIGHT),
                    expected_mode="RGB",
                    require_pillow=True,
                )
                if shipped_info["sha256"] != CANONICAL_FIGURE_SHA256:
                    raise ValueError(
                        f"Shipped {CANONICAL_FIGURE_REL} digest mismatch: "
                        f"expected {CANONICAL_FIGURE_SHA256}, got {shipped_info['sha256']}"
                    )
            print(
                f"[PASS] generate_figure.py --check-only: witness mathematically verified | "
                f"rendered PNG valid ({EXPECTED_WIDTH}x{EXPECTED_HEIGHT} RGB, sha256={rendered_sha[:16]}...)"
            )
            return 0

        require(bound is not None, "Missing bound output target")
        out_path = publish_figure_guarded(rendered_bytes, bound)
        size_kb = len(rendered_bytes) / 1024.0
        print(f"Generated {out_path} ({EXPECTED_WIDTH}x{EXPECTED_HEIGHT}, {size_kb:.1f} KB)")
        return 0
    finally:
        if bound is not None:
            bound.close()


def _expect_value_error(fn, expected_substr: str, label: str) -> None:
    try:
        fn()
    except ValueError as exc:
        if expected_substr not in str(exc):
            raise ValueError(
                f"{label}: expected {expected_substr!r}, got {exc!r}"
            ) from exc
        return
    raise ValueError(f"{label}: unexpectedly succeeded")


def run_selftest(repo_root: pathlib.Path = ROOT) -> int:
    """Self-contained hardening tests for figure generation and atomic publication."""
    resolved_repo = resolve_posix_path_strict(str(repo_root), expect="directory")
    shipped_png = read_regular_file_bytes(resolved_repo / "figures" / "diagnostic.png")
    shipped_info = validate_png_bytes(
        shipped_png,
        expected_size=(EXPECTED_WIDTH, EXPECTED_HEIGHT),
        expected_mode="RGB",
        require_pillow=True,
    )
    require(
        shipped_info["sha256"] == CANONICAL_FIGURE_SHA256,
        "Shipped diagnostic.png SHA-256 mismatch in selftest",
    )

    sums, k = load_and_verify_diagnostic_witness(
        str(resolved_repo / "witnesses" / "C5_GP_8_3.txt")
    )
    rendered_png = render_diagnostic_png_bytes(sums, k)
    rendered_sha = hashlib.sha256(rendered_png).hexdigest()

    with tempfile.TemporaryDirectory(prefix="fig_selftest_") as tmpdir:
        tmp = pathlib.Path(tmpdir)

        # 1. External --output-dir and -o atomic publish succeed.
        out_dir = tmp / "out_dir"
        generate_figure(
            repo_root=resolved_repo, raw_output_dir=str(out_dir), check_only=False
        )
        written1 = read_regular_file_bytes(out_dir / "diagnostic.png")
        require(written1 == rendered_png, "Published --output-dir PNG mismatch")

        out_file = tmp / "nested" / "custom.png"
        generate_figure(
            repo_root=resolved_repo, raw_output=str(out_file), check_only=False
        )
        written2 = read_regular_file_bytes(out_file)
        require(written2 == rendered_png, "Published -o PNG mismatch")

        # 2. Tampered external witness rejected BEFORE rendering or --check-only success.
        raw_witness = read_regular_file_bytes(
            resolved_repo / "witnesses" / "C5_GP_8_3.txt"
        )
        bad_witness = tmp / "bad_witness.txt"
        lines = raw_witness.decode("ascii").split("\n")
        toks = lines[1].split(" ")
        toks[2] = "2"
        lines[1] = " ".join(toks)
        bad_witness.write_bytes("\n".join(lines).encode("ascii"))
        _expect_value_error(
            lambda: generate_figure(
                repo_root=resolved_repo,
                raw_witness=str(bad_witness),
                check_only=True,
            ),
            "ordinary_collision",
            "selftest-bad-witness-check-only",
        )

        # 3. Blocking external .git and .GIT (both ancestor and tail).
        ext_git = tmp / "ext_a" / ".git"
        ext_git.mkdir(parents=True)
        ext_upper = tmp / "ext_b" / ".GIT"
        ext_upper.mkdir(parents=True)
        for bad_target, label in [
            (str(ext_git / "diagnostic.png"), "ext-git-ancestor"),
            (str(ext_upper / "diagnostic.png"), "ext-GIT-ancestor"),
            (str(ext_git), "ext-git-tail"),
            (str(ext_upper), "ext-GIT-tail"),
        ]:
            _expect_value_error(
                lambda p=bad_target: generate_figure(
                    repo_root=resolved_repo, raw_output=p, check_only=False
                ),
                ".git",
                f"selftest-{label}",
            )

        # 4. Blocking trailing '/', '/.', symlink, file/../, and in-repo non-canonical writes.
        reg_file = tmp / "plain.txt"
        reg_file.write_bytes(b"x\n")
        sym_out = tmp / "sym.png"
        os.symlink(str(tmp / "real_target.png"), str(sym_out))
        _expect_value_error(
            lambda: generate_figure(
                repo_root=resolved_repo, raw_output=str(out_file) + "/", check_only=False
            ),
            "must not end with '/'",
            "selftest-out-slash",
        )
        _expect_value_error(
            lambda: generate_figure(
                repo_root=resolved_repo, raw_output=str(out_file) + "/.", check_only=False
            ),
            "must not end with '.'",
            "selftest-out-dot",
        )
        _expect_value_error(
            lambda: generate_figure(
                repo_root=resolved_repo,
                raw_output=str(reg_file) + "/../out.png",
                check_only=False,
            ),
            "Non-directory traversal",
            "selftest-out-file-dotdot",
        )
        _expect_value_error(
            lambda: generate_figure(
                repo_root=resolved_repo, raw_output=str(sym_out), check_only=False
            ),
            "Symlink",
            "selftest-out-symlink",
        )
        _expect_value_error(
            lambda: generate_figure(
                repo_root=resolved_repo,
                raw_output=str(resolved_repo / "figures" / "other.png"),
                check_only=False,
            ),
            "Refusing to write inside repository",
            "selftest-inrepo-noncanonical",
        )

        # 5. Canonical overwrite protection & mixed-case canonical alias normalization.
        mock_repo = tmp / "mock_repo"
        (mock_repo / "figures").mkdir(parents=True)
        (mock_repo / "figures" / "diagnostic.png").write_bytes(shipped_png)

        # 5a. If rendered bytes differ from pinned canonical digest, MUST refuse to overwrite.
        if rendered_sha != CANONICAL_FIGURE_SHA256:
            bound_mismatch = preflight_bind_output_target(
                str(mock_repo / "figures" / "diagnostic.png"), repo_root=mock_repo
            )
            _expect_value_error(
                lambda: publish_figure_guarded(
                    rendered_png,
                    bound_mismatch,
                    pinned_canonical_sha256=CANONICAL_FIGURE_SHA256,
                ),
                "Refusing to overwrite canonical",
                "selftest-canonical-mismatch",
            )
            require(
                read_regular_file_bytes(mock_repo / "figures" / "diagnostic.png")
                == shipped_png,
                "Canonical PNG must remain untouched on digest mismatch",
            )

        # 5b. When bytes match pinned canonical digest, mixed-case alias when absent normalizes to exact diagnostic.png.
        os.unlink(str(mock_repo / "figures" / "diagnostic.png"))
        bound_alias = preflight_bind_output_target(
            str(mock_repo / "figures" / "DIAGNOSTIC.PNG"), repo_root=mock_repo
        )
        require(bound_alias.is_canonical, "Mixed-case alias must resolve as canonical")
        require(
            bound_alias.leaf_name == "diagnostic.png",
            "Canonical alias must normalize to exact diagnostic.png",
        )
        published_canonical = publish_figure_guarded(
            shipped_png,
            bound_alias,
            pinned_canonical_sha256=CANONICAL_FIGURE_SHA256,
        )
        require(
            published_canonical.name == "diagnostic.png",
            "Published canonical path must be diagnostic.png",
        )
        require(
            "diagnostic.png" in os.listdir(str(mock_repo / "figures")),
            "Exact lowercase diagnostic.png must exist on disk",
        )
        require(
            read_regular_file_bytes(mock_repo / "figures" / "diagnostic.png")
            == shipped_png,
            "Republished canonical PNG bytes mismatch",
        )

    print(
        f"[PASS] generate_figure.py --selftest: verification, PNG validation, .git/path guards, "
        f"canonical protection & alias normalization passed (optimize={sys.flags.optimize})"
    )
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate and validate figures/diagnostic.png from verified witness data."
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Verify witness mathematically, render in memory, and validate PNG without writing.",
    )
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="Run built-in hardening self-tests in a temporary directory and exit.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Target directory for diagnostic.png (raw POSIX path).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default=None,
        help="Target output file path (raw POSIX path).",
    )
    parser.add_argument(
        "--witness",
        type=str,
        default=None,
        help="Optional witness file path (raw POSIX path).",
    )
    parser.add_argument(
        "--repo-root",
        type=str,
        default=None,
        help="Optional repository root directory (raw POSIX path).",
    )
    args = parser.parse_args(argv)

    repo_root = (
        ROOT
        if args.repo_root is None
        else resolve_posix_path_strict(args.repo_root, expect="directory")
    )

    if args.selftest:
        return run_selftest(repo_root)
    return generate_figure(
        repo_root=repo_root,
        raw_witness=args.witness,
        raw_output=args.output,
        raw_output_dir=args.output_dir,
        check_only=args.check_only,
    )


if __name__ == "__main__":
    sys.exit(main())
