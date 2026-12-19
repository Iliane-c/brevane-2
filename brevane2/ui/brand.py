"""Brévane OS identity: a B whose upper bowl is cold (refrigeration) and lower bowl warm (professional kitchens).

The white stem holds both together: the link the product makes between field and office, Paris and Lyon.
"""

from __future__ import annotations

from pathlib import Path

COLD, WARM, LINK, INK, BG = "#7DD3FC", "#FDBA74", "#F8FAFC", "#E5E7EB", "#0F172A"
FAVICON = Path(__file__).with_name("favicon.png")


def mark(size: int = 36, tile: bool = True) -> str:
    """The logo mark as inline SVG (no font, renders identically everywhere)."""
    bg = f'<rect width="40" height="40" rx="10" fill="{BG}" stroke="#1F2937"/>' if tile else ""
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg" aria-label="Brévane">{bg}'
            '<g transform="translate(0.8 0)">'
            f'<path d="M14 9.5H21.5A5 5 0 0 1 21.5 19.5H14Z" fill="{COLD}"/>'
            f'<path d="M14 20.5H22.5A5.5 5.5 0 0 1 22.5 31.5H14Z" fill="{WARM}"/>'
            f'<rect x="10.5" y="9.5" width="4.5" height="22" rx="1.2" fill="{LINK}"/></g></svg>')


def lockup(sub: str = "", size: int = 36) -> str:
    """Mark + wordmark, for headers."""
    s = f'<div class="s">{sub}</div>' if sub else ""
    return (f'<div class="logo">{mark(size)}<div><div class="t">Brévane <span class="os">OS</span></div>{s}</div></div>')


if __name__ == "__main__":
    import cairosvg
    cairosvg.svg2png(bytestring=mark(64).encode(), write_to=str(FAVICON), output_width=128, output_height=128)
    print("written", FAVICON)
