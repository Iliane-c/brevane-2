"""Side view of a service van whose shelves show tomorrow's probable parts: on board, to load, to order."""

from __future__ import annotations

COL = {"onboard": ("#052E22", "#34D399"), "load": ("#2A1A05", "#FBBF24"), "order": ("#2A1212", "#F87171")}


def van_svg(parts: list[tuple[str, str]], width: int = 340) -> str:
    """parts = [(ref, status)] with status in onboard | load | order. Up to 12 shown."""
    slots = ""
    cols, w, h, gx, gy, x0, y0 = 4, 52, 24, 6, 7, 22, 30
    for i in range(12):
        r, c = divmod(i, cols)
        x, y = x0 + c * (w + gx), y0 + r * (h + gy)
        if i < len(parts):
            ref, st = parts[i]
            fill, stroke = COL[st]
            code = ref.split("-")[0]
            slots += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
                      f'<text x="{x + w / 2}" y="{y + h / 2 + 3.5}" text-anchor="middle" fill="{stroke}" '
                      f'style="font:600 10px JetBrains Mono,ui-monospace,monospace">{code}</text><title>{ref}</title>')
        else:
            slots += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="none" stroke="#1F2937" '
                      f'stroke-dasharray="3 3"/>')
    return f'''<svg viewBox="0 0 340 150" width="100%" style="max-width:{width}px;display:block" role="img" aria-label="van">
  <rect x="8" y="16" width="246" height="108" rx="10" fill="#0E141F" stroke="#334155" stroke-width="1.5"/>
  <line x1="16" y1="54" x2="246" y2="54" stroke="#1F2937"/><line x1="16" y1="85" x2="246" y2="85" stroke="#1F2937"/>
  {slots}
  <path d="M254 46 H292 Q306 46 314 62 L330 92 Q332 96 332 102 V124 H254 Z" fill="#0E141F" stroke="#334155" stroke-width="1.5"/>
  <path d="M262 54 H290 Q298 54 304 64 L316 88 H262 Z" fill="#132235" stroke="#1E3A5F"/>
  <rect x="4" y="122" width="332" height="6" rx="3" fill="#1F2937"/>
  <circle cx="64" cy="130" r="13" fill="#0B0F17" stroke="#475569" stroke-width="3"/><circle cx="64" cy="130" r="4" fill="#475569"/>
  <circle cx="286" cy="130" r="13" fill="#0B0F17" stroke="#475569" stroke-width="3"/><circle cx="286" cy="130" r="4" fill="#475569"/>
</svg>'''
