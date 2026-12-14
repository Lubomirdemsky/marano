#!/usr/bin/env python3
"""Static checks for the Marano site.

No Node, no dependencies — stdlib only. Run before every deploy:

    python check_site.py

Exit code 0 means every check passed.
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "index.html"

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}

failures: list[str] = []
warnings: list[str] = []


def fail(message: str) -> None:
    failures.append(message)


def warn(message: str) -> None:
    warnings.append(message)


class Audit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, dict]] = []
        self.ids: dict[str, int] = {}
        self.headings: list[tuple[str, str]] = []
        self.links: list[dict] = []
        self.images: list[dict] = []
        self.iframes: list[dict] = []
        self.html_attrs: dict[str, str | None] = {}
        self.in_title = False
        self.title: list[str] = []
        self.meta: dict[str, str] = {}
        self._current_heading: str | None = None
        self._heading_text: list[str] = []
        self.labels: list[str] = []
        self.form_controls = 0

    # -- element start -----------------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)

        if tag == "html":
            self.html_attrs = a

        if tag == "title":
            self.in_title = True

        if a.get("id"):
            self.ids[a["id"]] = self.ids.get(a["id"], 0) + 1

        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._current_heading = tag
            self._heading_text = []

        if tag == "a":
            self.links.append(a)

        if tag == "img":
            self.images.append(a)
        if tag == "iframe":
            self.iframes.append(a)

        if tag == "meta" and a.get("name"):
            self.meta[a["name"]] = a.get("content", "")

        if tag == "label":
            if a.get("for"):
                self.labels.append(a["for"])
        if tag in ("input", "select", "textarea"):
            self.form_controls += 1

        if tag not in VOID:
            self.stack.append((tag, a))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

        if tag == self._current_heading:
            text = re.sub(r"\s+", " ", "".join(self._heading_text)).strip()
            self.headings.append((tag, text))
            self._current_heading = None

        # pop to the matching tag, tolerating unclosed children
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        if self._current_heading:
            self._heading_text.append(data)


def check_local_reference(value: str, source: str) -> None:
    """A relative URL must point at a file that exists."""
    if not value or value.startswith(("#", "mailto:", "tel:", "data:", "javascript:")):
        return

    parsed = urlparse(value)
    if parsed.scheme in ("http", "https") or value.startswith("//"):
        return

    target = (ROOT / parsed.path).resolve()
    if not target.exists():
        fail(f"{source}: missing file -> {value}")


def main() -> int:
    if not PAGE.exists():
        print("index.html not found — run build.py first", file=sys.stderr)
        return 1

    raw = PAGE.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        print(f"index.html is not valid UTF-8: {exc}", file=sys.stderr)
        return 1

    # --- encoding ---------------------------------------------------------
    if not text.lstrip().lower().startswith("<!doctype html>"):
        fail("missing <!DOCTYPE html>")

    if 'charset="utf-8"' not in text.lower() and 'charset=utf-8' not in text.lower():
        fail("missing <meta charset='utf-8'>")

    if not re.search(r'charset=["\']?utf-8', text, re.I):
        fail("charset is not declared as utf-8")

    diacritics = "áäčďéíĺľňóôŕšťúýž"
    if not any(ch in text for ch in diacritics):
        warn("no Slovak diacritics found — check the copy survived encoding")

    parser = Audit()
    parser.feed(text)

    # --- document ---------------------------------------------------------
    lang = parser.html_attrs.get("lang")
    if lang != "sk":
        fail(f"<html lang> is {lang!r}, expected 'sk'")

    title = re.sub(r"\s+", " ", "".join(parser.title)).strip()
    if not 25 <= len(title) <= 65:
        warn(f"<title> length is {len(title)} chars (target 25–65): {title!r}")

    description = parser.meta.get("description", "")
    if not description:
        fail("missing meta description")
    elif not 70 <= len(description) <= 170:
        warn(f"meta description is {len(description)} chars (target 70–170)")

    if "viewport" not in parser.meta:
        fail("missing viewport meta")

    # --- structure --------------------------------------------------------
    for element_id, count in parser.ids.items():
        if count > 1:
            fail(f"duplicate id '{element_id}' appears {count} times")

    h1s = [h for h in parser.headings if h[0] == "h1"]
    if len(h1s) != 1:
        fail(f"expected exactly one <h1>, found {len(h1s)}")
    elif not h1s[0][1]:
        fail("<h1> is empty")

    levels = [int(h[0][1]) for h in parser.headings]
    previous = 0
    for level in levels:
        if previous and level > previous + 1:
            fail(f"heading level jumps from h{previous} to h{level}")
            break
        previous = level

    if not parser.headings:
        fail("no headings found")

    # --- images -----------------------------------------------------------
    for image in parser.images:
        src = image.get("src", "")
        if "alt" not in image:
            fail(f"<img> without alt: {src}")
        if not src:
            fail("<img> without src")
            continue
        check_local_reference(src, "img")
        if not image.get("width") or not image.get("height"):
            warn(f"<img> without width/height (layout shift): {src}")

    # --- iframes ----------------------------------------------------------
    for frame in parser.iframes:
        if not frame.get("title"):
            fail("iframe without a title attribute")
        src = frame.get("src", "")
        if src and not src.startswith("https://"):
            warn(f"iframe is not https: {src}")

    # --- links ------------------------------------------------------------
    for link in parser.links:
        href = link.get("href", "")
        if not href:
            fail("anchor without href")
            continue
        check_local_reference(href, "a")

        if href.startswith(("#",)):
            target = href[1:]
            if target and target not in parser.ids:
                fail(f"anchor target does not exist: {href}")

        external = href.startswith("http://") or href.startswith("https://")
        if external:
            rel = (link.get("rel") or "").lower()
            if link.get("target") == "_blank" and "noopener" not in rel:
                fail(f"target=_blank without rel=noopener: {href}")
            if "noopener" in rel and "noreferrer" not in rel:
                warn(f"rel=noopener without noreferrer: {href}")

    # --- security ---------------------------------------------------------
    csp = ""
    match = re.search(
        r'http-equiv=["\']Content-Security-Policy["\'][^>]*?content=(?P<q>["\'])(?P<val>.*?)(?P=q)',
        text,
        re.I | re.S,
    )
    if not match:
        fail("no Content-Security-Policy meta tag")
    else:
        csp = match.group("val").lower()
        for directive in ("default-src", "script-src", "frame-src", "object-src"):
            if directive not in csp:
                warn(f"CSP is missing {directive}")
        if "unsafe-eval" in csp:
            fail("CSP allows unsafe-eval")
        if "unsafe-inline" in csp and "script-src" in csp.split("style-src")[0]:
            warn("CSP appears to allow inline scripts")
        if "strict-origin-when-cross-origin" not in parser.meta.get("referrer", ""):
            warn("referrer policy is not strict-origin-when-cross-origin")

    # inline event handlers defeat CSP and are an XSS foot-gun
    if re.search(r"\son(?:click|load|error|mouseover|focus)\s*=", text, re.I):
        fail("inline event handler attribute found")

    # inline style attributes need 'unsafe-inline' in style-src
    if re.search(r"\sstyle=", text, re.I):
        fail("inline style attribute found (breaks the CSP)")

    # no hardcoded secrets of any shape
    for pattern in (r"sk-[A-Za-z0-9]{16,}", r"AKIA[0-9A-Z]{16}", r"ghp_[A-Za-z0-9]{20,}"):
        if re.search(pattern, text):
            fail(f"possible hardcoded secret matching {pattern}")

    # --- fonts ------------------------------------------------------------
    if "fonts.googleapis.com" in text and "preconnect" not in text:
        warn("Google Fonts used without preconnect")

    # --- assets referenced from CSS --------------------------------------
    css = ROOT / "styles.css"
    if not css.exists():
        fail("styles.css missing")
    else:
        css_text = css.read_text(encoding="utf-8")
        for asset in re.findall(r'url\(["\']?(?!data:|#|%23)([^"\')]+)', css_text):
            if asset.startswith("http"):
                continue
            if not (ROOT / asset).exists():
                fail(f"styles.css references missing file: {asset}")

    # --- report -----------------------------------------------------------
    print()
    print("Marano site check")
    print("=" * 52)
    print(f"page        : {PAGE.name} ({len(raw) / 1024:.1f} KB)")
    print(f"headings    : {len(parser.headings)}")
    menu_items = len(re.findall(r'class="menu__item(?:\s|")', text))
    print(f"menu items  : {menu_items}")
    print(f"images      : {len(parser.images)}")
    print(f"links       : {len(parser.links)}")

    if warnings:
        print(f"\nwarnings ({len(warnings)})")
        for item in warnings:
            print(f"  ~ {item}")

    if failures:
        print(f"\nFAILED ({len(failures)})")
        for item in failures:
            print(f"  x {item}")
        print()
        return 1

    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
