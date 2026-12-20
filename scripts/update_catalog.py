#!/usr/bin/env python3
"""Auto-discover virtual lab HTML files and update index.html + README.md.

Zero external dependencies. Safe to run repeatedly (idempotent).
"""

from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = REPO_ROOT / "index.html"
README_PATH = REPO_ROOT / "README.md"

SKIP_DIRS = {".git", ".github", "scripts", "templates", "node_modules"}

LABS_START = "<!-- AUTO-GENERATED-LABS:START -->"
LABS_END = "<!-- AUTO-GENERATED-LABS:END -->"
COUNT_RE = re.compile(
    r"(Technical-SVG Interactive Laboratory\s*•\s*)(\d+)(\s*Complete Modules)"
)
EXTRA_COUNT_RE = re.compile(
    r"(<!-- AUTO-GENERATED-EXTRA-COUNT:START -->)(.*?)(<!-- AUTO-GENERATED-EXTRA-COUNT:END -->)",
    re.S,
)
README_EXTRA_START = "<!-- AUTO-GENERATED-EXTRA-README:START -->"
README_EXTRA_END = "<!-- AUTO-GENERATED-EXTRA-README:END -->"


def get_git_author(rel_posix: str) -> str:
    """Return the author who first added the file, or 'Contributor' if untracked."""
    for args in (
        ["git", "log", "--diff-filter=A", "--follow", "--format=%an", "-n", "1", "--", rel_posix],
        ["git", "log", "--format=%an", "-n", "1", "--", rel_posix],
    ):
        try:
            res = subprocess.run(
                args,
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            name = res.stdout.strip()
            if name:
                return name
        except OSError:
            break
    return "Contributor"


def extract_metadata(path: Path) -> tuple[str, str]:
    """Extract clean title and optional description from an HTML lab file."""
    text = path.read_text(encoding="utf-8", errors="ignore")

    title_match = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    raw_title = re.sub(r"\s+", " ", html.unescape(title_match.group(1))).strip() if title_match else path.stem
    clean_title = re.sub(r"^(?:Virtual Lab Simulator|Science Lab)\s*\|\s*", "", raw_title).strip()

    desc_match = re.search(
        r'<meta\s+[^>]*name=["\']description["\'][^>]*content=["\']([^"\']+)["\']',
        text,
        re.I,
    )
    if desc_match:
        desc = re.sub(r"\s+", " ", html.unescape(desc_match.group(1))).strip()
    else:
        p_match = re.search(r"<p[^>]*class=[\"'][^\"']*text-\[11px\][^\"']*[\"'][^>]*>(.*?)</p>", text, re.I | re.S)
        if p_match:
            desc = re.sub(r"<[^>]+>", "", p_match.group(1))
            desc = re.sub(r"\s+", " ", html.unescape(desc)).strip()
        else:
            desc = "Interactive browser-based virtual lab simulation."

    return clean_title, desc


def format_category(rel_path: Path) -> str:
    """Human-readable category badge from parent folder."""
    if len(rel_path.parts) <= 1:
        return "GENERAL"
    folder = rel_path.parts[0]
    return re.sub(r"[-_]+", " ", folder).strip().upper()


def discover_html_labs() -> list[Path]:
    """Find all lab HTML files (excluding root index.html and ignored dirs)."""
    found: list[Path] = []
    for p in REPO_ROOT.rglob("*.html"):
        rel = p.relative_to(REPO_ROOT)
        if rel == Path("index.html"):
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        found.append(rel)
    return sorted(found, key=lambda x: x.as_posix().lower())


def get_curated_paths(index_html: str) -> set[str]:
    """Return normalized relative paths already linked outside the auto-generated block."""
    outside = re.sub(
        re.escape(LABS_START) + r".*?" + re.escape(LABS_END),
        "",
        index_html,
        flags=re.S,
    )
    linked: set[str] = set()
    for href in re.findall(r'href="([^"]+)"', outside):
        if href.startswith(("http://", "https://", "#", "mailto:")):
            continue
        norm = href.lstrip("./").rstrip("/")
        linked.add(norm.lower())
    return linked


def is_curated(rel: Path, curated: set[str]) -> bool:
    posix = rel.as_posix().lower()
    if posix in curated:
        return True
    if rel.name.lower() == "index.html" and rel.parent.as_posix().lower() in curated:
        return True
    return False


def build_card(rel: Path) -> str:
    rel_posix = rel.as_posix()
    href = "./" + quote(rel_posix, safe="/")
    title, desc = extract_metadata(REPO_ROOT / rel)
    category = format_category(rel)
    author = get_git_author(rel_posix)

    return f"""        <a href="{href}" class="group block bg-white rounded-2xl border-2 border-indigo-200 p-5 shadow-sm hover:shadow-xl hover:border-indigo-500 transition-all duration-200">
            <div class="flex items-center justify-between gap-2 mb-2.5">
                <span class="px-2.5 py-1 rounded-lg bg-indigo-600 text-white font-mono text-[11px] font-extrabold">{html.escape(category)}</span>
                <span class="text-[10.5px] font-bold text-indigo-800 bg-indigo-50 px-2 py-0.5 rounded-full border border-indigo-200">By {html.escape(author)}</span>
            </div>
            <h2 class="text-base font-extrabold text-slate-900 group-hover:text-indigo-700 transition mb-1.5">{html.escape(title)}</h2>
            <p class="text-xs text-slate-600 leading-relaxed mb-3">{html.escape(desc)}</p>
            <div class="text-xs font-bold text-indigo-600 group-hover:translate-x-1 transition-transform">Launch Lab &rarr;</div>
        </a>"""


def build_readme_rows(labs: list[Path]) -> str:
    if not labs:
        return "| _No additional labs yet_ | — | — |"
    rows = []
    for rel in labs:
        rel_posix = rel.as_posix()
        href = "./" + quote(rel_posix, safe="/")
        title, _ = extract_metadata(REPO_ROOT / rel)
        category = format_category(rel).title()
        author = get_git_author(rel_posix)
        rows.append(f"| {title} | {category} | [`{rel_posix}`]({href}) | {author} |")
    return "\n".join(rows)


def update_files() -> None:
    index_html = INDEX_PATH.read_text(encoding="utf-8")
    all_labs = discover_html_labs()
    curated = get_curated_paths(index_html)
    extra_labs = [rel for rel in all_labs if not is_curated(rel, curated)]

    # Build auto-generated cards block for index.html
    if extra_labs:
        cards_html = "\n\n".join(build_card(rel) for rel in extra_labs)
        block = f"{LABS_START}\n{cards_html}\n        {LABS_END}"
    else:
        block = f"{LABS_START}\n        {LABS_END}"

    if LABS_START in index_html and LABS_END in index_html:
        new_index = re.sub(
            re.escape(LABS_START) + r".*?" + re.escape(LABS_END),
            block,
            index_html,
            flags=re.S,
        )
    else:
        raise RuntimeError(f"Missing {LABS_START} / {LABS_END} markers in index.html")

    total_count = len(all_labs)
    new_index = COUNT_RE.sub(lambda m: f"{m.group(1)}{total_count}{m.group(3)}", new_index)

    label = f"{len(extra_labs)} Auto-Discovered Lab" + ("" if len(extra_labs) == 1 else "s")
    new_index = EXTRA_COUNT_RE.sub(lambda m: f"{m.group(1)}{label}{m.group(3)}", new_index)

    if new_index != index_html:
        INDEX_PATH.write_text(new_index, encoding="utf-8")
        print(f"Updated index.html ({total_count} total labs, {len(extra_labs)} auto-discovered)")
    else:
        print(f"index.html already up to date ({total_count} total labs)")

    # Update README.md auto-generated extra section if markers exist
    if README_PATH.exists():
        readme = README_PATH.read_text(encoding="utf-8")
        if README_EXTRA_START in readme and README_EXTRA_END in readme:
            rows = build_readme_rows(extra_labs)
            new_readme = re.sub(
                re.escape(README_EXTRA_START) + r".*?" + re.escape(README_EXTRA_END),
                f"{README_EXTRA_START}\n{rows}\n{README_EXTRA_END}",
                readme,
                flags=re.S,
            )
            if new_readme != readme:
                README_PATH.write_text(new_readme, encoding="utf-8")
                print("Updated README.md")
            else:
                print("README.md already up to date")


if __name__ == "__main__":
    update_files()
