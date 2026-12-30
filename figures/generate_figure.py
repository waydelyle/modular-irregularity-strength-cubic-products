#!/usr/bin/env python3
"""
Generate figures/diagnostic.png directly from the verified witness
witnesses/C5_GP_8_3.txt. Uses Pillow (PIL) and Arial or DejaVu Sans.
"""

from __future__ import annotations

import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verification"))
from verify_all import build_cartesian_with_cycle, build_h_from_witness_id, parse_witness_file, verify_labeling_edges


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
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
    raise RuntimeError("Arial or DejaVu Sans font required to render diagnostic.png")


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
    fnt = load_font(size, bold)
    parts = text.split("\u25a1")
    box_size = int(round(size * 0.56))
    box_stroke = max(2, int(round(size * (0.095 if bold else 0.075))))
    pad = int(round(size * 0.12))

    # Measure total width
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


def main() -> None:
    witness_path = ROOT / "witnesses" / "C5_GP_8_3.txt"
    name, n, k, weighted_edges = parse_witness_file(witness_path)
    m, h, r, h_edges = build_h_from_witness_id(name)
    expected = build_cartesian_with_cycle(m, h, h_edges)
    sums = verify_labeling_edges(n, r + 2, expected, weighted_edges, k)

    W, H = 2400, 1430
    im = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(im)

    ink = "#102f48"
    muted = "#456075"
    teal = "#006961"
    rust = "#ad420b"
    rule = "#b9c8d0"
    callout_bg = "#f3f7f9"
    callout_border = "#c9d9e0"

    # Kicker with unified Cartesian product symbol □
    draw_text_with_square(
        d, 95, 76,
        "MODULAR IRREGULARITY STRENGTH   /   CARTESIAN PRODUCT   /   C5 \u25a1 GP(8, 3)",
        35, teal, bold=True,
    )

    # Headline leading strictly with ms(C_m □ H)
    draw_text_with_square(
        d, 93, 174,
        "ms(C5 \u25a1 GP(8, 3)) = 17 via 80 consecutive sums",
        74, ink, bold=True,
    )

    # Subtitle stating exact theorem formula and cell meaning
    draw_text_with_square(
        d, 95, 266,
        "Exact theorem for cubic H with a perfect matching (m >= 4, 4 | N): ms(C_m \u25a1 H) = 1 + ceil((N - 1)/5).",
        40, muted, bold=False,
    )
    draw_text_with_square(
        d, 95, 322,
        "Each cell is one vertex sum in [5, 84] (complete residue system mod 80); columns pair spoke endpoints.",
        38, muted, bold=False,
    )

    # Heatmap table
    x0 = 335
    cell_w = 122
    header_y = 438
    draw_text_with_square(d, 95, header_y + 6, "Layer", 38, muted, bold=True)
    for j in range(8):
        x = x0 + 2 * cell_w * j
        draw_text_with_square(d, x + cell_w, header_y, f"Spoke {j}", 35, muted, bold=True, anchor_x="m")
        d.line((x + 4, header_y + 42, x + 2 * cell_w - 9, header_y + 42), fill="#9eb3bd", width=4)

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
            d.rectangle((x + 3, y, x + cell_w - (10 if j % 2 else 2), y + 90), fill=bg)
            fg = ink if v < 53 else "#ffffff"
            draw_text_with_square(d, x + cell_w // 2 - 2, y + 46, str(v), 45, fg, bold=True, anchor_x="m")

    # Legend for modular wrap-around
    d.rectangle((96, 1054, 138, 1096), fill=rust)
    draw_text_with_square(
        d, 162, 1075,
        "Sums 80 to 84 wrap to residues 0 to 4 (mod 80); sums 5 to 79 occupy residues 5 to 79 directly.",
        38, ink, bold=False,
    )

    # Qualified C100 □ Petersen comparator + unread Togni (2000) disclosure box
    d.rounded_rectangle((96, 1134, 2294, 1264), radius=12, fill=callout_bg, outline=callout_border, width=3)
    draw_text_with_square(
        d, 128, 1175,
        "C100 \u25a1 Petersen (N = 1000): exact ms = 201 vs generic bounds (s <= 509, ms <= 1000); Togni (2000) compound bound unread.",
        34, ink, bold=True,
    )
    draw_text_with_square(
        d, 128, 1227,
        "Caveat: No ordinary-s priority claimed (every C_m \u25a1 H is a Togni 2000 compound graph, full text unread; Q5 and tori known).",
        32, muted, bold=False,
    )

    # Footer bar
    d.line((96, 1308, 2294, 1308), fill=rule, width=3)
    draw_text_with_square(
        d, 96, 1368,
        "Arm A: 3 layers (triple swap). Arm B: 2 layers.",
        36, muted, bold=False,
    )
    draw_text_with_square(
        d, 2294, 1368,
        f"200 edges   /   labels 1 to {k}   /   exact ms = {k}",
        36, teal, bold=True, anchor_x="r",
    )

    out_path = ROOT / "figures" / "diagnostic.png"
    im.save(out_path, dpi=(300, 300), optimize=True)
    size_kb = out_path.stat().st_size / 1024.0
    print(f"Generated {out_path} ({W}x{H}, {size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
