#!/usr/bin/env python3
"""Render the hero pillars and product showcases from tools/products.json into index.html (tr) and en/index.html (en).

Only the text between the pillars:start/end and products:start/end comments (and the count) is replaced,
so the rest of each page stays hand-editable. Usage: python3 tools/build.py
"""
import json
import pathlib
import re
import sys
from html import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = {"tr": ROOT / "index.html", "en": ROOT / "en" / "index.html"}

UI = {
    "tr": {"wip": "◐ YOLDA", "count": "{n} ürün", "download": "App Store'dan indir",
           "overview": "Tanıtım", "support": "Destek", "privacy": "Gizlilik", "path": "/{slug}/#tr", "anchor": "#tr"},
    "en": {"wip": "◐ IN PROGRESS", "count": "{n} products", "download": "Download on the App Store",
           "overview": "Overview", "support": "Support", "privacy": "Privacy", "path": "/{slug}/#en", "anchor": "#en"},
}
PT = "129851323"  # App Store Connect provider token; without it Apple does not count the ct campaign
ARROW = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 3v9.5M5.5 8.5 10 13l4.5-4.5M4 17h12"/></svg>'


def store(p, ct):
    return f'https://apps.apple.com/app/id{p["appStoreId"]}?pt={PT}&amp;ct={escape(ct)}&amp;mt=8'


def image(s, lang, lazy=True):
    """A real app screen: in a phone frame, or as a plain card cut from the store image."""
    src = f'/assets/img/{s["file"]}-{lang}.webp'
    w, h = webp_size(ROOT / src[1:])
    loading = ' loading="lazy"' if lazy else ""
    img = f'<img src="{src}" width="{w}" height="{h}"{loading} decoding="async" alt="{escape(s["alt"][lang])}"'
    if s["kind"] == "card":
        return img + ' class="card-shot">'
    return f'<div class="phone">{img}></div>'


def webp_size(path):
    """Width and height from a lossy WebP header, so the page reserves the space."""
    b = path.read_bytes()[:30]
    if b[12:16] != b"VP8 ":
        sys.exit(f"{path}: expected a lossy WebP without alpha")
    return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF


def pillar(p, lang):
    name = escape(p["name"][lang])
    return f"""<a class="pillar {p['theme']}" href="#{escape(p['slug'])}">
<span class="pillar-name"><img src="{escape(p['icon'])}" width="40" height="40" alt="">{name}</span>
{image(p['pillar'], lang, lazy=False)}
</a>"""


def live_card(p, i, lang):
    t = UI[lang]
    slug = p["slug"]
    facts = "".join(f"<li>{escape(x)}</li>" for x in p["facts"][lang])
    extra = "".join(f'<a href="{escape(l["href"])}">{escape(l["label"])}</a>' for l in p.get("extraLinks", {}).get(lang, []))
    shots = "\n".join(image(s, lang) for s in p["shots"])
    ct = p["ct"] + ("-en" if lang == "en" else "")
    return f"""<article class="show{' show-wide' if p.get('wide') else ''} {p['theme']}" id="{escape(slug)}">
<div class="show-text">
<div class="show-name"><img src="{escape(p['icon'])}" width="52" height="52" loading="lazy" alt="">{escape(p['name'][lang])}</div>
<h3>{escape(p['headline'][lang])}</h3>
<p>{escape(p['text'][lang])}</p>
<ul class="facts">{facts}</ul>
<a class="store" href="{store(p, ct)}">{ARROW}{t['download']}</a>
<div class="show-links"><a href="{escape(p.get("path", {}).get(lang) or t['path'].format(slug=slug))}">{t['overview']}</a>{extra}<a href="/{slug}/support/{t['anchor']}">{t['support']}</a><a href="/{slug}/privacy/{t['anchor']}">{t['privacy']}</a></div>
</div>
<div class="show-shots">
{shots}
</div>
</article>"""


def wip_card(p, i, lang):
    id_attr = f' id="{escape(p["id"])}"' if p.get("id") else ""
    link = ""
    if p.get("link"):  # optional: {"href": {"tr": ..., "en": ...}, "label": {"tr": ..., "en": ...}}
        link = f'<a class="accent" href="{escape(p["link"]["href"][lang])}">{escape(p["link"]["label"][lang])} →</a>'
    return f"""<div class="placeholder"{id_attr}>
<span class="idx">{i:02d}</span>
<div class="placeholder-body"><strong>{escape(p['title'][lang])}</strong><span>{escape(p['text'][lang])}</span>{link}</div>
<span class="status status-wip">{UI[lang]['wip']}</span>
</div>"""


def render(products, lang):
    cards = []
    for i, p in enumerate(products, 1):
        if p["status"] == "live":
            cards.append(live_card(p, i, lang))
        elif p["status"] == "wip":
            cards.append(wip_card(p, i, lang))
        else:
            sys.exit(f"unknown status: {p['status']}")
    return cards


def main():
    products = json.loads((ROOT / "tools" / "products.json").read_text(encoding="utf-8"))["products"]
    for lang, page in PAGES.items():
        html = page.read_text(encoding="utf-8")
        block = "<!-- products:start -->\n" + "\n\n".join(render(products, lang)) + "\n<!-- products:end -->"
        html, n = re.subn(r"<!-- products:start -->.*?<!-- products:end -->", lambda _: block, html, flags=re.S)
        if n != 1:
            sys.exit(f"{page}: products markers not found")
        pillars = "<!-- pillars:start -->\n" + "\n".join(pillar(p, lang) for p in products if p["status"] == "live") + "\n<!-- pillars:end -->"
        html, n = re.subn(r"<!-- pillars:start -->.*?<!-- pillars:end -->", lambda _: pillars, html, flags=re.S)
        if n != 1:
            sys.exit(f"{page}: pillars markers not found")
        count = UI[lang]["count"].format(n=len(products))
        html, n = re.subn(r'(<span class="count">).*?(</span>)', lambda m: m.group(1) + count + m.group(2), html)
        if n != 1:
            sys.exit(f"{page}: count span not found")
        page.write_text(html, encoding="utf-8")
        print(f"updated {page.relative_to(ROOT)} ({len(products)} products)")


if __name__ == "__main__":
    main()
