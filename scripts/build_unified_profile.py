#!/usr/bin/env python3
"""
Builds a single seamless unified SVG (assets/profile-full.svg) by stacking:
  1. assets/profile-card.svg               (920 x 500)  y=0
  2. assets/tech-stack.svg                 (920 x 220)  y=500
  3. profile-3d-contrib/profile-ocean.svg  (920 x 462)  y=720
  4. assets/japanese-waves.jpg             (920 x 195)  y=1182

Combining all sections into one SVG eliminates GitHub Markdown's inline-image
line-box descender gaps so the entire profile renders as one continuous frame.
Uses Python standard library only (runs cleanly in GitHub Actions).
"""
import base64
import re
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)


def _dims(svg_root: ET.Element) -> tuple[int, int]:
    vb = svg_root.attrib.get("viewBox", "")
    parts = [float(p) for p in vb.replace(",", " ").split()] if vb else []
    if len(parts) == 4:
        return int(round(parts[2])), int(round(parts[3]))
    w = int(round(float(re.sub(r"[^\d.]", "", svg_root.attrib.get("width", "920")))))
    h = int(round(float(re.sub(r"[^\d.]", "", svg_root.attrib.get("height", "500")))))
    return w, h


def _scope_contrib_style(svg_root: ET.Element) -> None:
    """Scope the universal `*` selector in profile-ocean.svg so it won't override sibling sections."""
    for el in svg_root.iter():
        if el.tag.endswith("style") and el.text:
            el.text = re.sub(r"(^|\n)\s*\*\s*\{", r"\1.s-contrib * {", el.text)


def build() -> None:
    hero_el = ET.fromstring((ROOT / "assets/profile-card.svg").read_text(encoding="utf-8"))
    tech_el = ET.fromstring((ROOT / "assets/tech-stack.svg").read_text(encoding="utf-8"))
    contrib_el = ET.fromstring((ROOT / "profile-3d-contrib/profile-ocean.svg").read_text(encoding="utf-8"))
    _scope_contrib_style(contrib_el)

    w_hero, h_hero = _dims(hero_el)
    w_tech, h_tech = _dims(tech_el)
    w_contrib, h_contrib = _dims(contrib_el)
    h_waves = 195

    W = 920
    H = h_hero + h_tech + h_contrib + h_waves

    out = ET.Element(f"{{{SVG_NS}}}svg", {
        "viewBox": f"0 0 {W} {H}",
        "width": str(W),
        "height": str(H),
        "role": "img",
        "aria-label": "Jason Pham — Ocean GitHub Profile",
    })

    defs = ET.SubElement(out, f"{{{SVG_NS}}}defs")
    cp = ET.SubElement(defs, f"{{{SVG_NS}}}clipPath", {"id": "unified-frame-clip"})
    ET.SubElement(cp, f"{{{SVG_NS}}}rect", {
        "x": "0.5", "y": "0.5",
        "width": str(W - 1), "height": str(H - 1),
        "rx": "14", "ry": "14",
    })

    body = ET.SubElement(out, f"{{{SVG_NS}}}g", {"clip-path": "url(#unified-frame-clip)"})

    # Solid seamless backdrop
    ET.SubElement(body, f"{{{SVG_NS}}}rect", {
        "x": "0", "y": "0", "width": str(W), "height": str(H), "fill": "#06090f",
    })

    y = 0
    for el, h, cls in [
        (hero_el, h_hero, "s-hero"),
        (tech_el, h_tech, "s-tech"),
        (contrib_el, h_contrib, "s-contrib"),
    ]:
        el.attrib["x"] = "0"
        el.attrib["y"] = str(y)
        el.attrib["width"] = str(W)
        el.attrib["height"] = str(h)
        el.attrib["class"] = cls
        body.append(el)
        y += h

    # Japanese waves footer embedded as self-contained data URI
    waves_jpg = ROOT / "assets/japanese-waves.jpg"
    waves_png = ROOT / "assets/japanese-waves.png"
    if waves_jpg.exists():
        mime = "image/jpeg"
        b64 = base64.b64encode(waves_jpg.read_bytes()).decode("ascii")
    else:
        mime = "image/png"
        b64 = base64.b64encode(waves_png.read_bytes()).decode("ascii")

    ET.SubElement(body, f"{{{SVG_NS}}}image", {
        "x": "0",
        "y": str(y),
        "width": str(W),
        "height": str(h_waves),
        "preserveAspectRatio": "none",
        "href": f"data:{mime};base64,{b64}",
        f"{{{XLINK_NS}}}href": f"data:{mime};base64,{b64}",
    })

    # Continuous outer rounded border over the entire unified frame
    ET.SubElement(out, f"{{{SVG_NS}}}rect", {
        "x": "1", "y": "1",
        "width": str(W - 2), "height": str(H - 2),
        "rx": "14", "ry": "14",
        "fill": "none",
        "stroke": "#1e3a5f",
        "stroke-width": "1.2",
    })

    out_path = ROOT / "assets/profile-full.svg"
    xml_str = ET.tostring(out, encoding="unicode")
    ET.fromstring(xml_str)  # validate XML
    out_path.write_text(xml_str, encoding="utf-8")
    print(f"Built {out_path} ({W}x{H}, {len(xml_str):,} bytes)")


if __name__ == "__main__":
    build()
