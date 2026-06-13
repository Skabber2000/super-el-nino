"""
Localization engine for the Super El Nino report.

Strategy: translate the *already-rendered* English HTML at the block level, so
the generator (build_html.py) is untouched and all numbers, hyperlinks, base64
figures and citations are preserved. Translatable units are the inner-HTML of
leaf text blocks (headings, paragraphs, list items, table cells, captions,
cards, callouts). Inline tags (<b>, <i>, <a>, <span>) ride along inside each
unit so sentence context and links survive translation.

Modes:
  python report/localize.py extract              -> i18n/segments_en.json
  python report/localize.py build <lang>         -> report_<lang>.html
  python report/localize.py build-all            -> all languages + index

Translation files live in report/i18n/translations/<lang>.json as a JSON object
mapping each English inner-HTML segment to its translation (missing -> English).
"""
from __future__ import annotations

import json
import os
import re
import sys

from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
EN_HTML = os.path.join(HERE, "SuperElNino_Europe_Report.html")
I18N = os.path.join(HERE, "i18n")
TRANS = os.path.join(I18N, "translations")

LANGS = {"en": "English", "uk": "Українська",
         "pt": "Português", "zh": "中文", "es": "Español",
         "fr": "Français", "ja": "日本語",
         "he": "עברית", "ar": "العربية"}
RTL = {"he", "ar"}

# Leaf text blocks to translate (inner-HTML units).
SELECTORS = ["h1", "h2", "h3", "p", "li", "figcaption", "td", "th"]
SELECTOR_CLASSES = ["sub", "lead", "l", "takeaway", "caveat", "src", "meta"]
_ALPHA = re.compile(r"[A-Za-zÀ-ɏ]{2,}")   # >=2 latin letters


def _soup() -> BeautifulSoup:
    with open(EN_HTML, encoding="utf-8") as f:
        return BeautifulSoup(f.read(), "lxml")


def _is_translatable(el) -> bool:
    # skip if it contains a block-level descendant we also select (avoid dupes)
    if el.find(["p", "li", "figcaption", "td", "th", "h1", "h2", "h3"]):
        return False
    if el.find("img"):
        return False
    inner = el.decode_contents().strip()
    if not inner or not _ALPHA.search(inner):
        return False
    return True


def _segments(soup: BeautifulSoup):
    """Yield (element, inner_html) for every translatable leaf block."""
    seen_ids = set()
    els = list(soup.find_all(SELECTORS))
    els += [e for e in soup.find_all("div", class_=SELECTOR_CLASSES)]
    for el in els:
        if id(el) in seen_ids:
            continue
        seen_ids.add(id(el))
        if _is_translatable(el):
            yield el, el.decode_contents().strip()


def extract() -> None:
    soup = _soup()
    segs = []
    seen = set()
    for _el, inner in _segments(soup):
        if inner not in seen:
            seen.add(inner)
            segs.append(inner)
    os.makedirs(I18N, exist_ok=True)
    with open(os.path.join(I18N, "segments_en.json"), "w", encoding="utf-8") as f:
        json.dump(segs, f, ensure_ascii=False, indent=1)
    # title too
    print(f"extracted {len(segs)} unique translatable segments "
          f"-> i18n/segments_en.json")


SWITCHER_CSS = """
.langbar{position:sticky;top:0;z-index:99;background:#0f1730;color:#cdd7ea;
font:13px/1 -apple-system,Segoe UI,Roboto,Arial,sans-serif;padding:8px 14px;
display:flex;flex-wrap:wrap;gap:6px;align-items:center;border-bottom:1px solid #2a3a68;}
.langbar b{color:#E8611A;margin-right:6px;font-weight:700;}
.langbar a{color:#cdd7ea;text-decoration:none;padding:3px 9px;border-radius:5px;
border:1px solid #2a3a68;}
.langbar a:hover{background:#1f2c52;}
.langbar a.active{background:#E8611A;color:#fff;border-color:#E8611A;}
[dir=rtl] .wrap{direction:rtl;text-align:right;}
[dir=rtl] td.lab,[dir=rtl] td[style*='left']{text-align:right!important;}
[dir=rtl] .langbar{direction:ltr;}
"""


def _switcher(active: str) -> str:
    links = "".join(
        f"<a class='{'active' if code == active else ''}' "
        f"href='report_{code}.html' hreflang='{code}' lang='{code}'>{name}</a>"
        for code, name in LANGS.items())
    return (f"<div class='langbar' dir='ltr'><b>&#127760;</b>"
            f"<span style='margin-right:8px;color:#9aa6bd'>Language:</span>{links}</div>")


def build(lang: str) -> str:
    tr = {}
    if lang != "en":
        path = os.path.join(TRANS, f"{lang}.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                with open(os.path.join(I18N, "segments_en.json"), encoding="utf-8") as f:
                    keys = json.load(f)
                if len(data) != len(keys):
                    print(f"  WARN [{lang}]: {len(data)} translations vs "
                          f"{len(keys)} segments (index zip may misalign)")
                tr = {k: v for k, v in zip(keys, data) if v and v != k}
            else:
                tr = data
    soup = _soup()

    # apply translations to each translatable block
    n_tr = 0
    for el, inner in _segments(soup):
        new = tr.get(inner)
        if new:
            frag = BeautifulSoup(new, "html.parser")
            el.clear()
            for child in list(frag.children):
                el.append(child)
            n_tr += 1

    # <title>
    if soup.title and soup.title.string:
        t = tr.get(soup.title.string.strip())
        if t:
            soup.title.string = t

    # html lang + dir, inject switcher CSS + bar
    html_tag = soup.find("html")
    if html_tag:
        html_tag["lang"] = lang
        if lang in RTL:
            html_tag["dir"] = "rtl"
    style = soup.new_tag("style")
    style.string = SWITCHER_CSS
    soup.head.append(style)
    bar = BeautifulSoup(_switcher(lang), "html.parser")
    soup.body.insert(0, bar)

    out = os.path.join(HERE, f"report_{lang}.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(str(soup))
    print(f"[{lang}] wrote {os.path.basename(out)} "
          f"({n_tr} segments translated)")
    return out


INDEX_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{font:16px/1.6 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
color:#1a2233;background:#f7f8fa;min-height:100vh;}
.hero{background:linear-gradient(135deg,#141E3C 0%,#1f2c52 55%,#2a3a68 100%);
color:#fff;padding:64px 28px 56px;text-align:center;}
.hero h1{font-size:38px;font-weight:800;line-height:1.15;}
.hero h1 .hl{color:#E8611A;}
.hero p{color:#c7d0e0;font-size:18px;max-width:720px;margin:14px auto 0;}
.wrap{max-width:880px;margin:-28px auto 0;padding:0 24px 60px;}
.pick{background:#fff;border:1px solid #dde2ea;border-radius:14px;padding:30px 28px;
box-shadow:0 8px 30px rgba(20,30,60,.08);}
.pick h2{font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;
color:#E8611A;margin-bottom:18px;text-align:center;}
.langs{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;}
.langs a{display:flex;flex-direction:column;gap:2px;padding:16px 18px;border-radius:10px;
border:1px solid #dde2ea;text-decoration:none;color:#141E3C;background:#fbfcfe;
transition:all .15s;}
.langs a:hover{border-color:#E8611A;box-shadow:0 4px 14px rgba(232,97,26,.15);
transform:translateY(-2px);}
.langs a .nat{font-size:18px;font-weight:700;}
.langs a .en{font-size:12.5px;color:#5b6675;}
.foot{text-align:center;color:#5b6675;font-size:13px;margin-top:26px;}
.foot a{color:#1d5fa8;}
@media(max-width:680px){.langs{grid-template-columns:repeat(2,1fr)}.hero h1{font-size:30px}}
"""
# native name, English label, ltr/rtl
LANG_META = {
    "en": ("English", "English"), "uk": ("Українська", "Ukrainian"),
    "pt": ("Português", "Portuguese"), "zh": ("中文", "Chinese"),
    "es": ("Español", "Spanish"), "fr": ("Français", "French"),
    "ja": ("日本語", "Japanese"), "he": ("עברית", "Hebrew"),
    "ar": ("العربية", "Arabic"),
}


def _index_html() -> str:
    cards = "".join(
        f'<a href="report_{c}.html" lang="{c}">'
        f'<span class="nat">{nat}</span><span class="en">{en}</span></a>'
        for c, (nat, en) in LANG_META.items())
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Super El Nino: A Global Risk Assessment</title>"
        "<meta name='description' content='A probabilistic, multilingual risk "
        "assessment of the next super El Nino — climate, economic and security "
        "consequences from the Pacific to Europe and the world.'>"
        f"<style>{INDEX_CSS}</style></head><body>"
        "<div class='hero'><h1>Super El Ni&ntilde;o: "
        "<span class='hl'>A Global Risk Assessment</span></h1>"
        "<p>Climate, economic and security consequences of the next very-strong "
        "El Ni&ntilde;o &mdash; from the equatorial Pacific to Europe, the wider "
        "world, the global economy and the security order.</p></div>"
        "<div class='wrap'><div class='pick'><h2>Choose your language</h2>"
        f"<div class='langs'>{cards}</div></div>"
        "<p class='foot'>Built on open observing-system data &bull; "
        "<a href='https://github.com/Skabber2000/super-el-nino'>source on GitHub</a>"
        "</p></div></body></html>")


def build_all() -> None:
    for code in LANGS:
        build(code)
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(_index_html())
    print("wrote index.html (styled landing page)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "extract"
    if cmd == "extract":
        extract()
    elif cmd == "build":
        build(sys.argv[2])
    elif cmd == "build-all":
        build_all()
    else:
        print(__doc__)
