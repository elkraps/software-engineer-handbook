"""Build offline editions from the website's ordered Markdown inventory."""
import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import runpy
import subprocess
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

HERE = Path(__file__).resolve().parent
FORMAT = HtmlFormatter(nowrap=True)


def color(code, language, attrs):
    try:
        lexer = get_lexer_by_name(language, stripnl=False, ensurenl=False)
    except ClassNotFound:
        return escape(code)
    return highlight(code, lexer, FORMAT)


@dataclass
class Entry:
    title: str
    path: Path | None
    children: list["Entry"]


def contents(items, title, prefix=()):
    result = []
    number = 0
    for item in items:
        label, value = next(iter(item.items()))
        if value == "index.md":
            result.append(Entry("Справочник", Path("README.md"), []))
            continue
        number += 1
        parts = (*prefix, number)
        children = []
        if isinstance(value, list):
            overview = value[0].get("Обзор")
            path = Path(overview).with_name("README.md") if overview else None
            children = contents(value[1:] if overview else value, title, parts)
        else:
            path = Path(value)
            label = title(path)
        result.append(Entry(".".join(map(str, parts)) + ". " + label, path, children))
    return result


def walk(entries, level=1):
    for entry in entries:
        yield entry, level
        yield from walk(entry.children, level + 1)


def outline(entries, keys):
    rows = []
    for entry in entries:
        nested = outline(entry.children, keys) if entry.children else ""
        rows.append(f'<li><a href="#{keys[entry.title]}">{escape(entry.title)}</a>{nested}</li>')
    return "<ol>" + "".join(rows) + "</ol>"


def normalize_diagram(source):
    # A note referring to its own enclosing state creates a graph cycle.
    if source.startswith("stateDiagram"):
        source = re.sub(r'(state "[^"]+" as (\w+)) \{\n(\s*note right of \2\n.*?end note)\n *\}',
                        r'\1\n\3', source, flags=re.S)
    if source.startswith("flowchart"):
        source = re.sub(r'\[([^"\[\]\n]*\([^"\[\]\n]*\)[^"\[\]\n]*)\]', r'["\1"]', source)
        source = source.replace('{Строка (xmin, xmax)}', '{"Строка (xmin, xmax)"}')
    return source


def section_id(chapter_id, fragment):
    return chapter_id + "-" + sha256(fragment.encode()).hexdigest()[:16]


def chapter(path, root, ids, slug, diagrams, links, anchors):
    md = MarkdownIt("commonmark", {"html": False, "highlight": color}).enable("table")
    text = (root / path).read_text()
    if path == Path("README.md"):
        text = "# Справочник\n\n" + text[text.index("## С чего начать"):].split("## Как внести вклад")[0]
    else:
        text = re.sub(r"^\[Главная\].*→.*\n", "", text)
        text = re.sub(r"\n---\n+[^\n]*\]\(README.md\)[^\n]*\s*\Z", "", text)
    tokens = md.parse(text)
    counts = Counter()
    skip = False
    kept = []
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            label = tokens[i + 1].content
            key = slug(label)
            number = counts[key]
            counts[key] += 1
            anchor = section_id(ids[path], key + (f"-{number}" if number else ""))
            if token.tag == "h2":
                skip = label == "Содержание"
            if token.tag == "h1":
                anchor = ids[path]
            if not skip:
                token.attrSet("id", anchor)
                anchors.add(anchor)
        if skip:
            continue
        if token.type == "fence" and token.info.strip() == "mermaid":
            token.content = normalize_diagram(token.content)
            file = sha256(token.content.encode()).hexdigest() + ".png"
            diagrams[file] = token.content
            token.type = "html_block"
            token.content = f'<p><img src="{file}" alt="Схема"/></p>\n'
        for child in token.children or []:
            if child.type != "link_open":
                continue
            url = urlsplit(child.attrGet("href"))
            if url.scheme or url.netloc:
                continue
            target = (root / path.parent / unquote(url.path)).resolve().relative_to(root) if url.path else path
            if (root / target).is_dir():
                target /= "README.md"
            fragment = unquote(url.fragment)
            dest = ids[target]
            if fragment and fragment not in ("содержание", slug_title(root / target, slug)):
                dest = section_id(dest, fragment)
            links.add(dest)
            child.attrSet("href", "#" + dest)
        kept.append(token)
    return md.renderer.render(kept, md.options, {})


def slug_title(path, slug):
    match = re.search(r"^# (.+)$", path.read_text(), re.M)
    return slug(match[1]) if match else ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version")
    parser.add_argument("--root", type=Path, default=HERE.parent)
    parser.add_argument("--output", type=Path, default=Path("dist"))
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9][0-9A-Za-z._-]*", args.version):
        parser.error("Expected a version such as v1.0.0")
    root = args.root.resolve()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    site = runpy.run_path(str(root / ".site/build.py"))
    tree = contents(site["navigation"](root), lambda p: site["title"](root / p))
    entries = list(walk(tree))
    depth = max(level for _, level in entries)
    if depth > 5:
        raise ValueError("No HTML heading level left for article subsections")
    keys = {entry.title: f"ch{i}" for i, (entry, _) in enumerate(entries)}
    ids = {e.path: keys[e.title] for e, _ in entries if e.path is not None}
    diagrams, links, anchors = {}, set(), set()
    chapters = []
    for entry, level in entries:
        path = entry.path
        key = keys[entry.title]
        heading = f'<h{level} id="{key}" class="chapter">{escape(entry.title)}</h{level}>'
        if path is None:
            chapters.append(heading + outline(entry.children, keys))
            continue
        html = chapter(path, root, ids, site["slug"], diagrams, links, anchors)
        if key not in anchors:
            raise ValueError(f"Missing title: {path}")
        # Reserve the upper heading levels for the book's navigation tree.
        def subsection(match):
            tag = min(6, depth + int(match[2]) - 1)
            return f"<{match[1]}h{tag}"
        html = re.sub(r"<(/?)h([2-6])(?=[ >])", subsection, html)
        chapters.append(re.sub(r"<h1[^>]*>.*?</h1>", lambda _: heading, html, count=1, flags=re.S))
    if links - anchors:
        raise ValueError(f"Missing targets: {links - anchors}")
    print(f"{len(ids)} chapters, {len(diagrams)} diagrams", flush=True)
    (out / "diagrams.json").write_text(json.dumps(diagrams))
    css = (HERE / "book.css").read_text() + FORMAT.get_style_defs("pre")
    cover = f'<section><b>ENGINEERING / {date.today().year}</b><h1>Software<br>Engineer<br>Handbook</h1><p>{args.version} · {date.today().isoformat()}</p></section>'
    head = '<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Software Engineer Handbook</title></head>'
    body = "".join(chapters) + "</body></html>"
    (out / "book.html").write_text(head.replace("</head>", f"<style>{css}</style></head><body>") + cover +
        '<h1>Содержание</h1><nav>' + outline(tree, keys) + '</nav>' + body)
    (out / "source.html").write_text(head + "<body>" + body)
    base = "software-engineer-handbook-" + args.version
    subprocess.run(["node", HERE / "render.mjs", base + ".pdf"], cwd=out, check=True)
    subprocess.run(["pandoc", "source.html", "-t", "epub3", "--toc", f"--toc-depth={depth}", f"--split-level={depth}",
                    "--epub-cover-image=cover.png", "-M", "title=Software Engineer Handbook",
                    "--css", HERE / "epub.css", "-M", "lang=ru", "-M", "subtitle=" + args.version,
                    "-M", "date=" + date.today().isoformat(), "-o", base + ".epub"], cwd=out, check=True)


if __name__ == "__main__":
    main()
