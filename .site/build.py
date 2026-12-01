"""Build a disposable website projection of the existing Markdown handbook."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unicodedata

from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
DOCS = HERE / ".build/docs"
ORDER = ["fundamentals", "languages", "backend", "architecture", "engineering", "ai", "learning-paths", "career", "resources"]
LABELS = {"languages": "Языки", "csharp-dotnet": "C# / .NET"}
PARSER = MarkdownIt()


def snapshot(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and not {".git", ".site", "__pycache__"}.intersection(p.relative_to(root).parts)}


def slug(text: str) -> str:
    return "".join("-" if c.isspace() else c for c in text.lower()
                   if c.isspace() or c in "_-" or unicodedata.category(c)[0] in "LNM")


def page_path(path: Path) -> Path:
    return path.with_name("index.md") if path.name == "README.md" else path


def title(path: Path) -> str:
    match = re.search(r"^# (.+)$", path.read_text(), re.M)
    return match[1] if match else "Software Engineer Handbook"


def project_markdown(text: str) -> str:
    """Keep source anchors stable and replace only parsed prose, never fenced code."""
    lines = text.splitlines(keepends=True)
    edits: dict[int, str] = {}
    counts: Counter[str] = Counter()
    protected: set[int] = set()
    tokens = PARSER.parse(text)
    toc_span = None
    for i, token in enumerate(tokens):
        if token.type in {"fence", "code_block"} and token.map:
            protected.update(range(*token.map))
        if token.type != "heading_open" or not token.map:
            continue
        heading = tokens[i + 1].content
        key = slug(heading)
        number = counts[key]
        counts[key] += 1
        anchor = key + (f"-{number}" if number else "")
        line = token.map[0]
        edits[line] = lines[line].rstrip() + " {#" + anchor + "}\n"
        if token.tag == "h2" and heading == "Содержание":
            end = next((t.map[0] for t in tokens[i + 1:]
                        if t.type == "heading_open" and t.tag == "h2" and t.map), len(lines))
            toc_span = (line, end)
    if toc_span:
        # The website has a live TOC sidebar; keep its old anchor for incoming links.
        for line in range(*toc_span):
            edits[line] = '<span id="содержание"></span>\n' if line == toc_span[0] else ""
    for i, line in enumerate(lines):
        if i in protected:
            continue
        line = edits.get(i, line)
        line = re.sub(r"(?<=[(/])README\.md(?=[)#\"'])", "index.md", line)
        if '<div align="center">' in line:
            line = line.replace('<div align="center">', '<div align="center" markdown="1" class="handbook-intro">')
        lines[i] = line
    return "".join(lines)


def navigation(directory: Path) -> list:
    entries = []
    index = directory / "README.md"
    if index.exists():
        entries.append({"Обзор": str(page_path(index.relative_to(SOURCE)))})
    paths = [p for p in directory.iterdir() if directory != SOURCE or p.name in ORDER]
    for path in sorted(paths, key=lambda p: (ORDER.index(p.name) if p.name in ORDER else 99, p.name)):
        if path.name.startswith(".") or path.name == "README.md":
            continue
        if path.is_dir():
            children = navigation(path)
            if children:
                name = LABELS.get(path.name, title(path / "README.md") if (path / "README.md").exists() else path.name)
                entries.append({name: children})
        elif path.suffix == ".md":
            number = re.match(r"(\d\d)-", path.name)
            name = (number[1] + ". " if number else "") + title(path).split(":", 1)[0]
            entries.append({name: str(page_path(path.relative_to(SOURCE)))})
    return entries


def toml_value(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(json.dumps(k, ensure_ascii=False) + " = " + toml_value(v) for k, v in value.items()) + " }"
    return json.dumps(value, ensure_ascii=False)


def prepare(site_url: str | None = None) -> None:
    # This directory is generated only; no user-authored files live here.
    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir(parents=True)
    for path in SOURCE.rglob("*"):
        relative = path.relative_to(SOURCE)
        if not path.is_file() or any(part.startswith(".") for part in relative.parts):
            continue
        if relative.parts[0] not in ORDER + ["README.md", "assets", "images"]:
            continue
        target = DOCS / page_path(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".md":
            target.write_text(project_markdown(path.read_text()))
        else:
            shutil.copy2(path, target)
    shutil.copytree(HERE / "assets", DOCS / "assets", dirs_exist_ok=True)
    template = (HERE / "zensical.toml").read_text()
    if site_url:
        from urllib.parse import urlsplit
        parsed = urlsplit(site_url)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc or parsed.query or parsed.fragment:
            raise ValueError("site-url must be an absolute HTTP(S) URL without query or fragment")
        template = re.sub(r'^site_url = .+$', "site_url = " + json.dumps(site_url.rstrip("/") + "/"), template, flags=re.M)
    nav = navigation(SOURCE)
    nav[0] = {"Главная": "index.md"}
    template = template.replace("[project]\n", "[project]\nnav = " + toml_value(nav) + "\n", 1)
    (HERE / ".build/zensical.toml").write_text(template.replace('".build/docs"', '"docs"').replace('".build/site"', '"site"'))
    print(f"Prepared {len(list(DOCS.rglob('*.md')))} pages", flush=True)


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--prepare-only", action="store_true")
    args.add_argument("--site-url", help="Override the production URL for local preview")
    parsed = args.parse_args()
    source_before = snapshot(SOURCE)
    subprocess.run([sys.executable, str(SOURCE / "scripts/validate_handbook.py"), "--root", str(SOURCE)], cwd=SOURCE, check=True)
    prepare(parsed.site_url)
    if not parsed.prepare_only:
        subprocess.run([str(Path(sys.executable).parent / "zensical"), "build", "--strict", "-f", str(HERE / ".build/zensical.toml")], cwd=HERE, check=True)
        subprocess.run([sys.executable, str(HERE / "check_site.py")], cwd=HERE, check=True)
    if source_before != snapshot(SOURCE):
        raise RuntimeError("Source files changed during build")
    print("Source unchanged", flush=True)


if __name__ == "__main__":
    main()
