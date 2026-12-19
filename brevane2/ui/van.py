"""Isometric (2.5D) cutaway of a service van, seen from the rear three-quarter: side panel and rear doors open and the shelves show tomorrow's probable parts.

Parts on board are solid green crates, parts to load tonight are amber crates, parts to order are dashed red outlines
(the slot is reserved but the part is not in either depot). Pure SVG, no library.
"""

from __future__ import annotations

from math import cos, radians, sin

C30, S30 = cos(radians(30)), sin(radians(30))
# status -> (top, front, side, stroke)
COL = {"onboard": ("#3FE0A6", "#22A97A", "#178060", "#6EE7B7"),
       "load": ("#FCD16A", "#E0A31C", "#B07C10", "#FDE68A"),
       "order": ("none", "none", "none", "#F87171")}
L, D, H = 150.0, 54.0, 72.0
# catalog family -> short English code printed on the crate
CODE = {"COMP": "COMP", "VEVAP": "EVAP", "VCOND": "COND", "DETEN": "TXV", "REGUL": "CTRL", "POMPE": "PUMP",
        "RESIS": "HEAT", "ELECV": "VALVE", "MOTEX": "MOTOR", "GENVA": "STEAM", "BRAS": "ARM", "SURCH": "BOILR",
        "JOINT": "SEAL", "THERM": "TSTAT", "SONDE": "PROBE", "CONTA": "RELAY", "CONDO": "CAP", "FILTR": "DRIER",
        "FLUID": "GAS", "CHARN": "HINGE"}       # cargo length (x), depth (y), height (z)
CAB = 52.0                        # cab length beyond the cargo box


def _p(x: float, y: float, z: float, ox: float, oy: float) -> tuple[float, float]:
    return ox + (x - y) * C30, oy + (x + y) * S30 - z


def _poly(pts, ox, oy, fill, stroke="none", sw=1.0, extra=""):
    d = " ".join(f"{u:.1f},{v:.1f}" for u, v in (_p(*q, ox, oy) for q in pts))
    return f'<polygon points="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>'


def _box(x, y, z, dx, dy, dz, ox, oy, top, front, side, stroke, dashed=False):
    """Faces visible from the viewer: top (+z), front (+y), right (+x)."""
    ex = 'stroke-dasharray="3 2.5"' if dashed else ""
    sw = 1.1 if dashed else 0.6
    return (_poly([(x, y, z + dz), (x + dx, y, z + dz), (x + dx, y + dy, z + dz), (x, y + dy, z + dz)], ox, oy, top, stroke, sw, ex)
            + _poly([(x, y + dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + dz), (x, y + dy, z + dz)], ox, oy, front, stroke, sw, ex)
            + _poly([(x + dx, y, z), (x + dx, y + dy, z), (x + dx, y + dy, z + dz), (x + dx, y, z + dz)], ox, oy, side, stroke, sw, ex))


def _label(x, y, z, text, ox, oy, color):
    """Text drawn on a +y face (skewed along the x axis)."""
    u, v = _p(x, y, z, ox, oy)
    return (f'<text transform="matrix({C30:.4f},{S30:.4f},0,1,{u:.1f},{v:.1f})" text-anchor="middle" fill="{color}" '
            f'style="font:700 7.5px JetBrains Mono,ui-monospace,monospace;letter-spacing:.02em">{text}</text>')


def _wheel(x, ox, oy):
    u, v = _p(x, D, 0, ox, oy)
    m = f"matrix({C30:.4f},{S30:.4f},0,1,{u:.1f},{v:.1f})"
    return (f'<g transform="{m}"><circle r="13" fill="#05080D" stroke="#334155" stroke-width="1.4"/>'
            f'<circle r="5.5" fill="#1F2937" stroke="#475569"/></g>')


def van_svg(parts: list[tuple[str, str]], width: int = 400) -> str:
    """parts = [(ref, status)] with status in onboard | load | order. Up to 12 shown (3 shelves x 4)."""
    ox, oy = (CAB + D) * C30 + 12, H + 12
    vw, vh = ox + L * C30 + 12, oy + (L + D) * S30 + 18
    s = []
    edge, inner = "#3B4A60", "#0B111B"
    roof_h, hood_h = H - 8, 30.0
    k = -CAB * 0.45
    s.append(_poly([(k, 0, roof_h), (0, 0, roof_h), (0, D, roof_h), (k, D, roof_h)], ox, oy, "#202C3E", edge, 1.0))
    s.append(_poly([(0, D, 0), (-CAB, D, 0), (-CAB, D, hood_h), (k, D, roof_h), (0, D, roof_h)], ox, oy, "#1A2535", edge, 1.2))
    s.append(_poly([(-6, D, 30), (k + 2, D, 30), (k + 2, D, roof_h - 6), (-6, D, roof_h - 6)], ox, oy, "#1E3A5F", "#38587F", 0.8))
    s.append(_poly([(k - 4, D, 30), (-CAB + 6, D, 30), (k - 4, D, roof_h - 8)], ox, oy, "#1E3A5F", "#38587F", 0.8))
    s.append(_poly([(-CAB + 4, D, 14), (-4, D, 14), (-4, D, 18), (-CAB + 4, D, 18)], ox, oy, "#38BDF8", "none", 0, 'fill-opacity=".7"'))
    s.append(_poly([(-CAB, D, 8), (-CAB + 5, D, 8), (-CAB + 5, D, 13), (-CAB, D, 13)], ox, oy, "#FDE68A", "none"))
    s.append(_wheel(-CAB * 0.6, ox, oy))
    # cargo interior: floor, back wall, bulkhead
    s.append(_poly([(0, 0, 0), (L, 0, 0), (L, D, 0), (0, D, 0)], ox, oy, "#0F1622", edge, 0.8))
    s.append(_poly([(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)], ox, oy, inner, edge, 0.8))
    s.append(_poly([(0, 0, 0), (0, D, 0), (0, D, H), (0, 0, H)], ox, oy, "#0D1420", edge, 0.8))
    # shelving along the back wall
    shelves = [3.0, 26.0, 49.0]
    sd = 24.0
    for z in shelves:
        s.append(_box(4, 0, z - 2.5, L - 8, sd, 2.5, ox, oy, "#1E293B", "#273449", "#1A2333", "#334155"))
    for xu in (4, L / 2, L - 6):
        s.append(_poly([(xu, sd, 0), (xu + 2, sd, 0), (xu + 2, sd, H - 4), (xu, sd, H - 4)], ox, oy, "#273449", "none"))
    # crates
    bw, bd, bh, gap = 26.0, 19.0, 14.0, 8.0
    for i in range(12):
        row, col = divmod(i, 4)
        x = 10 + col * (bw + gap)
        y, z = 3.0, shelves[row]
        if i < len(parts):
            ref, st = parts[i]
            top, front, side, stroke = COL.get(st, COL["order"])
            dashed = st == "order"
            g = _box(x, y, z, bw, bd, bh, ox, oy, top, front, side, stroke, dashed)
            g += _label(x + bw / 2, y + bd, z + bh / 2 - 3, CODE.get(ref.split("-")[0], ref.split("-")[0]), ox, oy, "#F87171" if dashed else "#06120D")
            s.append(f"<g><title>{ref}</title>{g}</g>")
    # roof outline, open side and open rear doors
    s.append(_poly([(0, 0, H), (L, 0, H), (L, D, H), (0, D, H)], ox, oy, "none", edge, 1.0))
    s.append(_poly([(0, D, 0), (L, D, 0), (L, D, H), (0, D, H)], ox, oy, "none", "#64748B", 1.2, 'stroke-dasharray="5 4"'))
    s.append(_poly([(L, 0, 0), (L, D, 0), (L, D, H), (L, 0, H)], ox, oy, "none", "#64748B", 1.2, 'stroke-dasharray="5 4"'))
    s.append(_wheel(L - 30, ox, oy))
    s.append(_poly([(L, D, 0), (L, D, 6), (L + 2, D, 6), (L + 2, D, 0)], ox, oy, "#F87171", "none"))
    shadow_u, shadow_v = _p((L - CAB) / 2, D / 2, 0, ox, oy)
    sh = f'<ellipse cx="{shadow_u:.1f}" cy="{shadow_v + 6:.1f}" rx="{(L + CAB) * 0.62:.0f}" ry="{D * 0.62:.0f}" fill="#000" fill-opacity=".28"/>'
    return (f'<svg viewBox="0 0 {vw:.0f} {vh:.0f}" width="100%" style="max-width:{width}px;display:block;margin:2px auto 0" '
            f'role="img" aria-label="Van shelves">{sh}{"".join(s)}</svg>')
