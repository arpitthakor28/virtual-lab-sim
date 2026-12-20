#!/usr/bin/env python3
"""Static validator & bug catcher for Virtual Lab Sim HTML modules.

Checks performed on every HTML file (errors fail CI; warnings are advisory):
  - HTML Errors:
      * Missing <!DOCTYPE html>, <title>, or viewport meta tag
      * Mismatched <script>, <style>, or <svg> tags
      * Broken relative href/src links pointing to missing local files
  - CSS Errors:
      * Unclosed CSS comments (/* ... */)
      * Unbalanced curly braces ({ vs }) in inline <style> blocks
      * Broken local url(...) asset references inside CSS
  - JS Errors:
      * Inline <script> syntax errors (verified with `node --check` if available)
  - Advisory Warnings:
      * Missing <html lang="..."> or <meta charset="...">
      * Duplicate DOM id attributes (outside <script>/<style>)
      * <img> tags missing alt attribute
      * Leftover `debugger;` statements in inline JS
      * Insecure http:// external URLs (mixed content on HTTPS / GitHub Pages)
      * Spaces in directory/file paths
      * Missing `../index.html` back-navigation link on lab pages
      * Missing <meta name="description">

Zero external Python dependencies.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".github", "scripts", "templates", "node_modules"}

SCRIPT_BLOCK_RE = re.compile(
    r"<script(?P<attrs>[^>]*)>(?P<body>.*?)</script>",
    re.I | re.S,
)
STYLE_BLOCK_RE = re.compile(r"<style[^>]*>(?P<body>.*?)</style>", re.I | re.S)
CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
CSS_URL_RE = re.compile(r"""url\(\s*['"]?([^'")]+)['"]?\s*\)""", re.I)
IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.I)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
ID_ATTR_RE = re.compile(r'\bid\s*=\s*"([^"]+)"')
LINK_RE = re.compile(r'\b(?:href|src)\s*=\s*"([^"]+)"', re.I)
NON_JS_SCRIPT_TYPES = {"application/json", "application/ld+json", "text/template", "importmap"}


def validate_css_block(css_text: str, page_path: Path, rel_posix: str, idx: int) -> list[str]:
    """Check inline CSS for unclosed comments, unbalanced braces, and broken local url()."""
    errs: list[str] = []

    # Check unclosed comments before stripping them
    if css_text.count("/*") != css_text.count("*/"):
        errs.append(f"{rel_posix}: CSS unclosed comment in inline <style> #{idx}")
    stripped = CSS_COMMENT_RE.sub("", css_text)

    # Remove quoted strings so braces inside content: "{}" don't cause false positives
    no_strings = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', "", stripped)
    depth = 0
    for ch in no_strings:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errs.append(f"{rel_posix}: CSS unexpected closing '}}' in inline <style> #{idx}")
                break
    if depth > 0:
        errs.append(f"{rel_posix}: CSS unclosed '{{' ({depth} remaining) in inline <style> #{idx}")

    # Check local url(...) references
    for raw_url in CSS_URL_RE.findall(stripped):
        u = raw_url.strip()
        if not u or u.startswith(("#", "http://", "https://", "data:", "//")):
            continue
        clean = unquote(u.split("#", 1)[0].split("?", 1)[0])
        if clean and not (page_path.parent / clean).resolve().exists():
            errs.append(f"{rel_posix}: Broken CSS url() -> {u} (in <style> #{idx})")

    return errs


def discover_html_files() -> list[Path]:
    files: list[Path] = []
    for p in REPO_ROOT.rglob("*.html"):
        rel = p.relative_to(REPO_ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        files.append(p)
    return sorted(files, key=lambda x: x.relative_to(REPO_ROOT).as_posix().lower())


def strip_non_dom(html_text: str) -> str:
    text = COMMENT_RE.sub("", html_text)
    text = SCRIPT_BLOCK_RE.sub("", text)
    text = STYLE_BLOCK_RE.sub("", text)
    return text


def check_js_syntax(node_bin: str, rel_posix: str, body: str, idx: int, is_module: bool) -> str | None:
    if not body.strip():
        return None
    suffix = ".mjs" if is_module else ".js"
    with tempfile.NamedTemporaryFile("w", suffix=suffix, encoding="utf-8", delete=False) as tf:
        tf.write(body)
        tmp_path = Path(tf.name)
    try:
        res = subprocess.run(
            [node_bin, "--check", str(tmp_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if res.returncode != 0:
            err_lines = (res.stderr or res.stdout).strip().splitlines()
            snippet = " | ".join(err_lines[:3])
            return f"{rel_posix}: JS syntax error in inline <script> #{idx}: {snippet}"
    finally:
        tmp_path.unlink(missing_ok=True)
    return None


def validate_file(path: Path, node_bin: str | None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    rel = path.relative_to(REPO_ROOT)
    rel_posix = rel.as_posix()
    is_root_index = rel == Path("index.html")

    content = path.read_text(encoding="utf-8", errors="replace")
    dom_only = strip_non_dom(content)

    # 1. Core HTML structure checks
    if not re.search(r"<!DOCTYPE\s+html>", content, re.I):
        errors.append(f"{rel_posix}: Missing <!DOCTYPE html>")
    if not re.search(r"<html\b[^>]*\blang\s*=", content, re.I):
        warnings.append(f"{rel_posix}: Missing lang attribute on <html>")
    if not re.search(r"<meta[^>]*charset\s*=", content, re.I):
        warnings.append(f"{rel_posix}: Missing <meta charset=\"...\">")
    if not re.search(r"<title[^>]*>.*?</title>", content, re.I | re.S):
        errors.append(f"{rel_posix}: Missing <title> tag")
    if not re.search(r'<meta[^>]*name=["\']viewport["\']', content, re.I):
        errors.append(f"{rel_posix}: Missing viewport <meta> tag")

    # 2. Check for mismatched <script>, <style>, and <svg> tags
    for tag in ("script", "style", "svg"):
        open_count = len(re.findall(rf"<{tag}\b", content, re.I))
        close_count = len(re.findall(rf"</{tag}>", content, re.I))
        if open_count != close_count:
            errors.append(f"{rel_posix}: Mismatched <{tag}> tags ({open_count} open, {close_count} close)")

    # 2b. Validate inline CSS blocks
    for idx, m in enumerate(STYLE_BLOCK_RE.finditer(content), start=1):
        errors.extend(validate_css_block(m.group("body"), path, rel_posix, idx))

    # 3. Validate inline JS syntax via node --check & hygiene warnings
    for idx, m in enumerate(SCRIPT_BLOCK_RE.finditer(content), start=1):
        attrs = m.group("attrs") or ""
        if re.search(r'\bsrc\s*=', attrs, re.I):
            continue
        type_m = re.search(r'\btype\s*=\s*["\']([^"\']+)["\']', attrs, re.I)
        stype = type_m.group(1).strip().lower() if type_m else ""
        if stype in NON_JS_SCRIPT_TYPES:
            continue
        body = m.group("body")
        if re.search(r"(^|[^\w$])debugger\s*;", body):
            warnings.append(f"{rel_posix}: Leftover `debugger;` statement in inline <script> #{idx}")
        if node_bin:
            err = check_js_syntax(node_bin, rel_posix, body, idx, stype == "module")
            if err:
                errors.append(err)

    # 3b. Check <img> tags for missing alt attributes
    for img_tag in IMG_TAG_RE.findall(dom_only):
        if not re.search(r'\balt\s*=', img_tag, re.I):
            warnings.append(f"{rel_posix}: <img> tag missing alt attribute")

    # 4. Check relative local href/src links (outside script/style/comments)
    for raw in LINK_RE.findall(dom_only):
        href = raw.strip()
        if (
            not href
            or href.startswith(("#", "http://", "https://", "mailto:", "tel:", "data:", "javascript:", "//"))
            or "${" in href
        ):
            continue
        clean = unquote(href.split("#", 1)[0].split("?", 1)[0])
        if not clean:
            continue
        target = (path.parent / clean).resolve()
        if not target.exists():
            errors.append(f"{rel_posix}: Broken local link -> {href}")

    # 5. Duplicate DOM IDs (warning)
    id_counts = Counter(ID_ATTR_RE.findall(dom_only))
    dups = sorted(k for k, v in id_counts.items() if v > 1)
    if dups:
        warnings.append(f"{rel_posix}: Duplicate DOM id(s): {', '.join(dups[:8])}" + ("..." if len(dups) > 8 else ""))

    # 6. Mixed-content http:// links (excluding XML namespaces like www.w3.org)
    http_urls = sorted(
        {
            u
            for u in re.findall(r'http://[^\s"\'<>)]+', content)
            if "www.w3.org" not in u and "localhost" not in u and "127.0.0.1" not in u
        }
    )
    if http_urls:
        warnings.append(f"{rel_posix}: Non-HTTPS external URL(s): {', '.join(http_urls[:5])}")

    # 7. Hygiene warnings for lab pages
    if not is_root_index:
        if " " in rel_posix:
            warnings.append(f"{rel_posix}: Path contains spaces (prefer lowercase kebab-case)")
        if not re.search(r'href=["\'](?:\.\./index\.html|\.\./|/)["\']', dom_only):
            warnings.append(f"{rel_posix}: Missing back-link to ../index.html")
        if not re.search(r'<meta[^>]*name=["\']description["\']', content, re.I):
            warnings.append(f"{rel_posix}: Missing <meta name=\"description\"> (improves auto-catalog card)")

    return errors, warnings


def main() -> int:
    node_bin = shutil.which("node")
    if not node_bin:
        print("WARN: `node` not found on PATH; skipping inline JS syntax checks.")

    files = discover_html_files()
    all_errors: list[str] = []
    all_warnings: list[str] = []

    for f in files:
        errs, warns = validate_file(f, node_bin)
        all_errors.extend(errs)
        all_warnings.extend(warns)

    print(f"Scanned {len(files)} HTML files (JS syntax check: {'enabled' if node_bin else 'skipped'}).")
    if all_warnings:
        print(f"\nWarnings ({len(all_warnings)}):")
        for w in all_warnings:
            print(f"  WARN  {w}")
    if all_errors:
        print(f"\nErrors ({len(all_errors)}):")
        for e in all_errors:
            print(f"  ERROR {e}")
        return 1

    print("\nAll checks passed with 0 errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
