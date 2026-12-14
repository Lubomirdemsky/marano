#!/usr/bin/env python3
"""Generate site/index.html from menu.json + template.html.

The menu has ~95 items. Hand-editing that many rows in HTML invites typos and
drift, so prices live in menu.json and the page is generated from it.

Usage:
    python build.py
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MENU = ROOT / "menu.json"
TEMPLATE = ROOT / "template.html"
OUTPUT = ROOT / "index.html"

PLACEHOLDER_NAV = "<!-- @menu-nav -->"
PLACEHOLDER_MENU = "<!-- @menu -->"


def esc(value: str) -> str:
    """Escape text for HTML, keeping it readable in the source."""
    return html.escape(str(value), quote=False)


def allergen_sup(allergens: list[int]) -> str:
    if not allergens:
        return ""
    joined = ",".join(str(a) for a in allergens)
    return f" <sup>{joined}</sup>"


def render_item(item: dict, currency: str) -> str:
    has_desc = bool(item.get("desc"))
    item_class = "menu__item" if has_desc else "menu__item menu__item--compact"
    parts: list[str] = [f'        <li class="{item_class}">']

    number = item.get("n")
    no_html = f'<span class="no">{esc(number)}</span>' if number else ""
    parts.append(
        f'          <span class="menu__item-name">{no_html}{esc(item["name"])}{allergen_sup(item.get("allergens", []))}</span>'
    )

    if has_desc:
        parts.append(f'          <p>{esc(item["desc"])}</p>')

    parts.append(f'          <span class="menu__item-price">{esc(item["price"])} {currency}</span>')

    if item.get("meta"):
        parts.append(f'          <span class="menu__item-meta">{esc(item["meta"])}</span>')

    parts.append("        </li>")
    return "\n".join(parts)


def render_section(section: dict, currency: str) -> str:
    items = "\n".join(render_item(i, currency) for i in section["items"])
    count = len(section["items"])

    return f"""      <div class="menu__section" id="{esc(section['id'])}" data-count="{count}">
        <div class="menu__section-head">
          <div class="menu__section-heading">
            <h3 class="menu__section-title">{esc(section['title'])}</h3>
            <p class="menu__section-sub">{esc(section['subtitle'])}</p>
          </div>
          <span class="menu__section-count" aria-hidden="true">{count}</span>
        </div>
        <ul class="menu__list">
{items}
        </ul>
      </div>"""


def render_nav(sections: list[dict]) -> str:
    return "\n".join(
        f'        <a href="#{esc(s["id"])}">{esc(s["nav"])}</a>' for s in sections
    )


def render_legend(data: dict, currency: str) -> str:
    rows = "\n".join(
        f'          <li><b>{esc(num)}</b> {esc(name)}</li>'
        for num, name in sorted(data["allergens"].items(), key=lambda kv: int(kv[0]))
    )
    total = sum(len(s["items"]) for s in data["sections"])

    return f"""      <div class="menu__legend">
        <h3>Alergény</h3>
        <ul>
{rows}
        </ul>
        <p class="menu__foot">
          {esc(data.get("note", ""))} Aktuálne ceny platia od {esc(data.get("updated", ""))}.
          Položiek v ponuke: {total}.
        </p>
      </div>"""


def main() -> int:
    for path in (MENU, TEMPLATE):
        if not path.exists():
            print(f"missing: {path}", file=sys.stderr)
            return 1

    data = json.loads(MENU.read_text(encoding="utf-8"))
    template = TEMPLATE.read_text(encoding="utf-8")

    currency = data.get("currency", "€")
    sections = data["sections"]

    menu_html = "\n".join(render_section(s, currency) for s in sections)
    menu_html += "\n" + render_legend(data, currency)

    page = template.replace(PLACEHOLDER_NAV, render_nav(sections))
    page = page.replace(PLACEHOLDER_MENU, menu_html)

    if PLACEHOLDER_MENU in page or PLACEHOLDER_NAV in page:
        print("template placeholders were not replaced", file=sys.stderr)
        return 1

    OUTPUT.write_text(page, encoding="utf-8")

    total = sum(len(s["items"]) for s in sections)
    print(f"built {OUTPUT.name}: {len(sections)} sections, {total} items, {len(page):,} bytes")

    # Cheap structural self-check: every price in the data must appear in the output.
    missing = [
        f'{i["name"]} {i["price"]}'
        for s in sections
        for i in s["items"]
        if i["price"] not in page
    ]
    if missing:
        print(f"warning: {len(missing)} price(s) not found in output", file=sys.stderr)

    # Guard against unrendered template tokens or double-escaped entities.
    for bad in ("&amp;amp;", "{{", "}}"):
        if bad in page:
            print(f"warning: output contains {bad!r}", file=sys.stderr)

    stray = re.findall(r"<sup></sup>", page)
    if stray:
        print(f"warning: {len(stray)} empty allergen marker(s)", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
