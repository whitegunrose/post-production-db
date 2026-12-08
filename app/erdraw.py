"""Draw a readable ER diagram as SVG for the presentation screen.

Box positions are fixed (PROJECT and STAFF are the two hubs) so the
diagram fits a projector. Everything inside the boxes, and every line,
comes from MySQL's catalog at request time. A table that isn't in LAYOUT
(added later) is placed in an extra row at the bottom.

Notation (crow's foot): two bars = exactly one; circle + crow's foot =
zero or more.
"""
from markupsafe import Markup, escape

COLS = [125, 390, 640, 890, 1135]
ROWS = [95, 310, 525]
LAYOUT = {
    "CLIENT": (0, 0), "PROJECT_DUE_DATE_HISTORY": (1, 0), "ASSET": (2, 0), "BOOKING": (3, 0), "ROOM": (4, 0),
    "PROJECT_CLIENT": (0, 1), "PROJECT": (1, 1), "PROJECT_ASSIGNMENT": (2, 1), "STAFF": (3, 1),
    "SHOT": (1, 2), "VERSION": (2, 2), "SHOT_DUE_DATE_HISTORY": (3, 2),
}
BOX_W, HEAD, ROW_H = 210, 32, 25
HUBS = {"PROJECT", "STAFF"}


def _clip(cx, cy, w, h, tx, ty):
    """Point where the line from the box centre toward (tx, ty) leaves the box."""
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    t = min((w / 2) / abs(dx) if dx else float("inf"), (h / 2) / abs(dy) if dy else float("inf"))
    return cx + dx * t, cy + dy * t


def _hits(x1, y1, x2, y2, r, pad=6):
    """True if the segment (x1,y1)-(x2,y2) passes through rectangle r (Liang-Barsky)."""
    rx0, ry0, rx1, ry1 = r[0] - pad, r[1] - pad, r[2] + pad, r[3] + pad
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p_, q_ in ((-dx, x1 - rx0), (dx, rx1 - x1), (-dy, y1 - ry0), (dy, ry1 - y1)):
        if p_ == 0:
            if q_ < 0:
                return False
            continue
        t = q_ / p_
        if p_ < 0:
            if t > t1:
                return False
            t0 = max(t0, t)
        else:
            if t < t0:
                return False
            t1 = min(t1, t)
    return t0 < t1


def _elbow(child, parent, lanes, gaps, lane_use, side_use):
    """Route child -> parent along the empty lanes between columns and rows."""
    (cc, cr), (pc, pr) = child["pos"], parent["pos"]

    def nudge(key, step=12):
        k = lane_use.get(key, 0)
        lane_use[key] = k + 1
        return ((k + 1) // 2) * step * (1 if k % 2 else -1)

    def port(box, side):
        k = side_use.get((id(box), side), 0)
        side_use[(id(box), side)] = k + 1
        y = box["cy"] + ((k + 1) // 2) * 16 * (1 if k % 2 else -1)
        x = box["cx"] + (box["w"] / 2 if side == "r" else -box["w"] / 2)
        return x, y

    go_right = pc > cc or (pc == cc and cc == 0)
    lane_c = cc if go_right else cc - 1           # lane beside the child
    lane_p = pc - 1 if go_right else pc            # lane beside the parent, facing the child
    if pc == cc:
        lane_p = lane_c
    sx, sy = port(child, "r" if go_right else "l")
    ex, ey = port(parent, "l" if (go_right and pc != cc) else "r" if pc != cc else ("r" if go_right else "l"))
    lx1 = lanes[lane_c] + nudge(("lane", lane_c))
    if lane_c == lane_p:
        return f"M{sx:.1f} {sy:.1f} H{lx1:.1f} V{ey:.1f} H{ex:.1f}"
    gr = min(cr, pr) if pr != cr else cr
    gy = gaps.get(gr, (sy + ey) / 2) + nudge(("gap", gr))
    lx2 = lanes[lane_p] + nudge(("lane", lane_p))
    return f"M{sx:.1f} {sy:.1f} H{lx1:.1f} V{gy:.1f} H{lx2:.1f} V{ey:.1f} H{ex:.1f}"


def er_svg(tables, fks, layout=None, cols=None, rows=None, width=1260, box_w=None, font=15, row_h=None, pad=90,
           all_columns=False, unique_groups=None, row_gap=None, top=40, elbow=False):
    layout = layout or LAYOUT
    cols = cols or COLS
    rows_y = rows or ROWS
    bw = box_w or BOX_W
    rh = row_h or ROW_H
    fk_cols = {(f["table"].upper(), f["column"]) for f in fks}
    # Columns that are unique only together, e.g. VERSION (ShotID, VersionNumber).
    group_cols = {}
    for tname, groups in (unique_groups or {}).items():
        for g in groups:
            for col in g:
                group_cols[(tname.upper(), col)] = True
    boxes = {}
    extra_x = 0
    for t in tables:
        name = t["label"]
        rows = []
        for c in t["columns"]:
            role = []
            if c["key"] == "PRI":
                role.append("PK")
            if (name, c["name"]) in fk_cols:
                role.append("FK")
            if c["key"] == "UNI":
                role.append("UK")
            if (name, c["name"]) in group_cols:
                role.append("UK*")
            if role or all_columns:
                rows.append((c["name"], ", ".join(role)))
        h = HEAD + len(rows) * rh + 8
        if name in layout:
            col, row = layout[name]
            cx, cy = cols[col], rows_y[row]
        else:  # not in the fixed layout: extra row
            cx, cy = cols[extra_x % len(cols)], rows_y[-1] + 215 + (extra_x // len(cols)) * 200
            extra_x += 1
        boxes[name] = {"cx": cx, "cy": cy, "w": bw, "h": h, "rows": rows, "pos": layout.get(name)}

    if row_gap is not None:
        tallest = {}
        for b in boxes.values():
            if b["pos"]:
                tallest[b["pos"][1]] = max(tallest.get(b["pos"][1], 0), b["h"])
        tops, y = {}, top
        for r in sorted(tallest):
            tops[r] = y
            y += tallest[r] + row_gap
        for b in boxes.values():
            if b["pos"]:
                b["cy"] = tops[b["pos"][1]] + b["h"] / 2
    height = max(b["cy"] + b["h"] / 2 for b in boxes.values()) + pad
    out = [f'<svg viewBox="0 0 {width} {height:.0f}" class="er" role="img" aria-label="Entity relationship diagram" '
           'preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">',
           '<defs>'
           '<marker id="one" viewBox="0 0 20 20" refX="20" refY="10" markerWidth="20" markerHeight="20" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
           '<path d="M10 3 V17 M15 3 V17" stroke="#55585e" stroke-width="1.8" fill="none"/></marker>'
           '<marker id="many" viewBox="0 0 26 20" refX="26" refY="10" markerWidth="26" markerHeight="20" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
           '<path d="M12 10 L26 2 M12 10 L26 10 M12 10 L26 18" stroke="#55585e" stroke-width="1.8" fill="none"/>'
           '<circle cx="6.5" cy="10" r="4" fill="#fff" stroke="#55585e" stroke-width="1.8"/></marker>'
           '</defs>']

    rects = {n: (b["cx"] - b["w"] / 2, b["cy"] - b["h"] / 2, b["cx"] + b["w"] / 2, b["cy"] + b["h"] / 2)
             for n, b in boxes.items()}
    # Vertical lanes between columns, horizontal gaps between rows (for routed lines).
    lanes = {i: (cols[i] + bw / 2 + cols[i + 1] - bw / 2) / 2 for i in range(len(cols) - 1)}
    row_bottoms, row_tops = {}, {}
    for b in boxes.values():
        if b["pos"]:
            r = b["pos"][1]
            row_bottoms[r] = max(row_bottoms.get(r, -1e9), b["cy"] + b["h"] / 2)
            row_tops[r] = min(row_tops.get(r, 1e9), b["cy"] - b["h"] / 2)
    gaps = {r: (row_bottoms[r] + row_tops[r + 1]) / 2 for r in row_bottoms if r + 1 in row_tops}
    lane_use, side_use = {}, {}

    # Lines first, so boxes sit on top of them.
    for f in fks:
        child, parent = boxes.get(f["table"].upper()), boxes.get(f["ref_table"].upper())
        if not child or not parent:
            continue
        same_row = child["pos"] and parent["pos"] and child["pos"][1] == parent["pos"][1]
        far = same_row and abs(child["pos"][0] - parent["pos"][0]) > 1
        if far:
            # Route around the boxes in between: below on the bottom row, above otherwise.
            below = child["pos"][1] == len(rows_y) - 1
            sgn = 1 if below else -1
            y1 = child["cy"] + sgn * child["h"] / 2
            y2 = parent["cy"] + sgn * parent["h"] / 2
            bend = max(y1, y2) + 60 if below else min(y1, y2) - 60
            d = f'M{child["cx"]:.1f} {y1:.1f} C{child["cx"]:.1f} {bend:.1f} {parent["cx"]:.1f} {bend:.1f} {parent["cx"]:.1f} {y2:.1f}'
        else:
            x1, y1 = _clip(child["cx"], child["cy"], child["w"], child["h"], parent["cx"], parent["cy"])
            x2, y2 = _clip(parent["cx"], parent["cy"], parent["w"], parent["h"], child["cx"], child["cy"])
            d = f"M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"
            others = [rects[n] for n in rects if n not in (f["table"].upper(), f["ref_table"].upper())]
            if elbow and any(_hits(x1, y1, x2, y2, r) for r in others):
                d = _elbow(child, parent, lanes, gaps, lane_use, side_use)
        title = escape(f'{f["table"].upper()}.{f["column"]} → {f["ref_table"].upper()}({f["ref_column"]})')
        out.append(f'<path d="{d}" fill="none" stroke="#8f8b83" stroke-width="1.8" marker-start="url(#many)" marker-end="url(#one)"><title>{title}</title></path>')

    for name, b in boxes.items():
        x, y = b["cx"] - b["w"] / 2, b["cy"] - b["h"] / 2
        head = "#D9902B" if name in HUBS else "#23252b"
        out.append(f'<g><rect x="{x:.1f}" y="{y:.1f}" width="{b["w"]}" height="{b["h"]:.1f}" rx="8" fill="#fff" stroke="#8f8b83" stroke-width="1.5"/>')
        out.append(f'<path d="M{x + 8:.1f} {y:.1f} H{x + b["w"] - 8:.1f} Q{x + b["w"]:.1f} {y:.1f} {x + b["w"]:.1f} {y + 8:.1f} V{y + HEAD:.1f} H{x:.1f} V{y + 8:.1f} Q{x:.1f} {y:.1f} {x + 8:.1f} {y:.1f} Z" fill="{head}"/>')
        size = font if len(name) <= 18 else font - 2
        out.append(f'<text x="{b["cx"]:.1f}" y="{y + 21:.1f}" text-anchor="middle" font-size="{size}" font-weight="700" fill="#fff" font-family="Source Sans 3, sans-serif">{escape(name)}</text>')
        for i, (col, role) in enumerate(b["rows"]):
            ty = y + HEAD + 18 + (rh - ROW_H) / 2 + i * rh
            out.append(f'<text x="{x + 12:.1f}" y="{ty:.1f}" font-size="{font}" fill="#1d1f23" font-family="Source Sans 3, sans-serif">{escape(col)}</text>')
            out.append(f'<text x="{x + b["w"] - 12:.1f}" y="{ty:.1f}" text-anchor="end" font-size="{font - 3}" font-weight="600" fill="#5f636a" font-family="Source Code Pro, monospace">{escape(role)}</text>')
        out.append('</g>')
    out.append('</svg>')
    return Markup("".join(out))


# Portrait layout for printed documents (3 columns, 4 rows). Chosen so no
# line passes through a box it doesn't connect to.
PORTRAIT = {
    "CLIENT": (0, 0), "BOOKING": (1, 0), "ROOM": (2, 0),
    "PROJECT_CLIENT": (0, 1), "ASSET": (1, 1), "PROJECT_DUE_DATE_HISTORY": (2, 1),
    "PROJECT": (0, 2), "PROJECT_ASSIGNMENT": (1, 2), "STAFF": (2, 2),
    "SHOT": (0, 3), "VERSION": (1, 3), "SHOT_DUE_DATE_HISTORY": (2, 3),
}
PORTRAIT_COLS = [130, 450, 795]
PORTRAIT_ROWS = [100, 345, 590, 835]


def er_svg_portrait(tables, fks):
    return er_svg(tables, fks, layout=PORTRAIT, cols=PORTRAIT_COLS, rows=PORTRAIT_ROWS, width=925, box_w=240,
                  font=18, row_h=29, pad=95)


def er_svg_portrait_full(tables, fks, unique_groups=None):
    """Every column, for the report's complete ER diagram."""
    return er_svg(tables, fks, layout=PORTRAIT, cols=PORTRAIT_COLS, rows=PORTRAIT_ROWS, width=925, box_w=240,
                  font=18, row_h=29, pad=95, all_columns=True, unique_groups=unique_groups, row_gap=105, top=30, elbow=True)
