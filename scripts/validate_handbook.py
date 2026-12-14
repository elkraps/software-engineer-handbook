#!/usr/bin/env python3
"""Read-only structural checks for a Markdown handbook (Python 3.10+)."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

try:
    from markdown_it import MarkdownIt
except ImportError:
    print("Missing dependency: install scripts/requirements.txt", file=sys.stderr)
    raise SystemExit(2)

CHECKS = {"numbering", "toc", "links", "breadcrumbs", "neighbors", "fences", "language"}
IGNORED = {".git", ".idea", ".venv", "__pycache__", ".pytest_cache", ".agents", ".codex", ".claude", ".site"}
CHAPTER = re.compile(r"^(\d+)-.+\.md$")
TOC_NAMES = {"содержание", "contents", "table of contents"}
INDEX_NAMES = TOC_NAMES | {"порядок чтения", "главы", "chapters"}


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    code: str
    message: str


@dataclass(frozen=True)
class Link:
    href: str
    label: str
    line: int
    image: bool = False


@dataclass(frozen=True)
class Heading:
    level: int
    title: str
    anchor: str
    line: int


@dataclass
class Document:
    path: Path
    text: str
    tokens: list
    headings: list[Heading] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)
    anchors: set[str] = field(default_factory=set)


def visible(children) -> str:
    return "".join(
        visible(t.children) if t.type == "image" and t.children else
        t.content if t.type in {"text", "code_inline", "image"} else
        " " if t.type in {"softbreak", "hardbreak"} else ""
        for t in children or []
    )


def slug(text: str) -> str:
    """GitHub-style Unicode heading IDs; preserve text from inline code."""
    return "".join(
        "-" if c.isspace() else c
        for c in text.lower()
        if c.isspace() or c in "_-" or unicodedata.category(c)[0] in "LNM"
    )


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values: set[str] = set()
        self.links: list[Link] = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if value and (name == "id" or (tag == "a" and name == "name")):
                self.values.add(value)
            if value and ((tag == "a" and name == "href") or (tag == "img" and name == "src")):
                self.links.append(Link(value, "", self.getpos()[0], tag == "img"))


def inline_links(token) -> list[Link]:
    result = []
    children = token.children or []
    line = token.map[0] + 1 if token.map else 1
    for i, child in enumerate(children):
        if child.type == "link_open":
            end = next((j for j in range(i + 1, len(children))
                        if children[j].type == "link_close"), len(children))
            result.append(Link(child.attrGet("href") or "", visible(children[i + 1:end]), line))
        elif child.type == "image":
            result.append(Link(child.attrGet("src") or "", visible(child.children), line, True))
    return result


def parse_document(path: Path, parser) -> Document:
    text = path.read_text(encoding="utf-8-sig")
    tokens = parser.parse(text)
    doc = Document(path, text, tokens)
    html = Anchors()
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            inline = tokens[i + 1]
            title = visible(inline.children)
            base = anchor = slug(title)
            suffix = 0
            while anchor in doc.anchors:
                suffix += 1
                anchor = f"{base}-{suffix}"
            doc.anchors.add(anchor)
            doc.headings.append(Heading(int(token.tag[1:]), title, anchor, token.map[0] + 1))
        elif token.type == "inline":
            doc.links.extend(inline_links(token))
            for child in token.children or []:
                if child.type == "html_inline":
                    fragment = Anchors()
                    fragment.feed(child.content)
                    html.values.update(fragment.values)
                    doc.links.extend(Link(l.href, l.label, token.map[0] + l.line, l.image) for l in fragment.links)
        elif token.type == "html_block":
            fragment = Anchors()
            fragment.feed(token.content)
            html.values.update(fragment.values)
            doc.links.extend(Link(l.href, l.label, token.map[0] + l.line, l.image) for l in fragment.links)
    doc.anchors.update(html.values)
    return doc


class Validator:
    def __init__(self, root: Path, checks=None, scopes=None):
        self.root = root.resolve()
        if not self.root.is_dir():
            raise ValueError(f"Handbook root is not a directory: {root}")
        self.checks = set(CHECKS if checks is None else checks)
        if self.checks - CHECKS:
            raise ValueError("Unknown checks: " + ", ".join(sorted(self.checks - CHECKS)))
        self.scopes = []
        for value in scopes or []:
            scope = (self.root / value).resolve()
            if not scope.is_relative_to(self.root) or not scope.exists():
                raise ValueError(f"Scope must exist inside the handbook root: {value}")
            self.scopes.append(scope)
        self.docs: dict[Path, Document] = {}
        self.findings: list[Finding] = []
        self.parser = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])
        self.selected: set[Path] = set()

    def add(self, path, line, code, message):
        relative = str(path.relative_to(self.root)) if path.is_relative_to(self.root) else str(path)
        self.findings.append(Finding(relative, line, code, message))

    def local(self, doc, href):
        url = urlsplit(href)
        if url.scheme or url.netloc:
            return None
        path = unquote(url.path)
        target = (self.root / path.lstrip("/") if path.startswith("/") else doc.path.parent / path).resolve() if path else doc.path
        return target, unquote(url.fragment)

    def in_scope(self, path):
        return not self.scopes or any(path == s or path.is_relative_to(s) for s in self.scopes)

    def load(self):
        for path in sorted(self.root.rglob("*.md")):
            if any(p in IGNORED for p in path.relative_to(self.root).parts):
                continue
            resolved = path.resolve()
            if not resolved.is_relative_to(self.root):
                if self.in_scope(path):
                    self.add(path, 1, "path-outside-root", "Markdown symlink escapes the handbook root")
                continue
            try:
                self.docs[resolved] = parse_document(resolved, self.parser)
                if self.in_scope(resolved):
                    self.selected.add(resolved)
            except (OSError, UnicodeError) as exc:
                self.add(path, 1, "read-error", str(exc))
        if not self.docs:
            self.add(self.root, 1, "empty-root", "No readable Markdown files found")
        elif self.root / "README.md" not in self.docs:
            self.add(self.root / "README.md", 1, "missing-home", "Handbook root needs a README.md home page")
        if self.docs and self.scopes and not self.selected:
            self.add(self.root, 1, "empty-scope", "Scope selects no readable Markdown files")

    def run(self):
        self.load()
        groups = defaultdict(list)
        for path in self.docs:
            if CHAPTER.match(path.name):
                groups[path.parent].append(path)
            elif path.name not in {"README.md", "INDEX.md"} and path.relative_to(self.root).parts[0] in {"backend", "fintech", "fundamentals", "architecture", "engineering", "ai", "languages"}:
                groups.setdefault(path.parent, [])
        for parent, chapters in sorted(groups.items()):
            chapters.sort(key=lambda p: (int(CHAPTER.match(p.name)[1]), p.name))
            if not any(p.parent == parent for p in self.selected):
                continue
            if "numbering" in self.checks:
                self.numbering(parent, chapters)
            if "neighbors" in self.checks:
                for i, path in enumerate(chapters):
                    if path in self.selected:
                        self.neighbors(self.docs[path], chapters[i - 1] if i else None,
                                       chapters[i + 1] if i + 1 < len(chapters) else None)
        for path in sorted(self.selected):
            doc = self.docs[path]
            chapter = bool(CHAPTER.match(path.name))
            if "links" in self.checks:
                self.links(doc)
            if "fences" in self.checks:
                self.fences(doc)
            if "language" in self.checks:
                relative = path.relative_to(self.root)
                if relative.parts[0] in {"fundamentals", "backend", "fintech", "architecture", "engineering", "ai"}:
                    for token in doc.tokens:
                        if token.type == "fence" and token.info.split() and token.info.split()[0].lower() in {"csharp", "cs", "c#"}:
                            self.add(path, token.map[0] + 1, "language-specific-code", "C# code belongs in languages/csharp-dotnet")
            if chapter and "toc" in self.checks:
                self.toc(doc)
            if "breadcrumbs" in self.checks and (chapter or (path.name == "README.md" and path.parent != self.root)):
                self.breadcrumbs(doc)
        self.findings = sorted(set(self.findings), key=lambda f: (f.path, f.line, f.code, f.message))
        return self.findings

    def links(self, doc):
        for link in doc.links:
            try:
                local = self.local(doc, link.href)
            except ValueError as exc:
                self.add(doc.path, link.line, "invalid-link", str(exc))
                continue
            if local is None:
                continue
            target, anchor = local
            if not target.is_relative_to(self.root):
                self.add(doc.path, link.line, "link-outside-root", f"Link escapes the handbook: {link.href}")
            elif not target.exists():
                self.add(doc.path, link.line, "missing-file", f"Missing local target: {link.href}")
            elif anchor and not link.image:
                if target.is_dir():
                    target = target / "README.md"
                if target.suffix.lower() == ".md":
                    destination = self.docs.get(target)
                    if destination is None or anchor not in destination.anchors:
                        self.add(doc.path, link.line, "missing-anchor", f"Missing heading/HTML anchor: {link.href}")

    def fences(self, doc):
        lines = doc.text.splitlines()
        for token in doc.tokens:
            if token.type != "fence":
                continue
            start, end = token.map
            last = lines[end - 1] if end else ""
            # Markdown parser identifies the fence; inspect its final line only for an actual closer.
            last = re.sub(r"^\s*(?:>\s*)+", "", last).strip()
            close = re.fullmatch(re.escape(token.markup[0]) + "{" + str(len(token.markup)) + r",}[ \t]*", last)
            if end - start < 2 or close is None:
                self.add(doc.path, start + 1, "unclosed-fence", f"Unclosed {token.markup} code fence")

    def section_links(self, doc, heading, end):
        return [link for link in doc.links if heading.line < link.line < end and not link.image]

    def numbering(self, parent, chapters):
        numbers = [int(CHAPTER.match(p.name)[1]) for p in chapters]
        duplicates = sorted(n for n, count in Counter(numbers).items() if count > 1)
        if duplicates:
            self.add(parent, 1, "duplicate-number", f"Repeated chapter numbers: {duplicates}")
        if sorted(set(numbers)) != list(range(1, len(set(numbers)) + 1)):
            self.add(parent, 1, "numbering-gap", f"Expected contiguous chapter numbers 01..N, found {numbers}")
        for path in chapters:
            number = int(CHAPTER.match(path.name)[1])
            if CHAPTER.match(path.name)[1] != f"{number:02d}":
                self.add(path, 1, "number-format", "Use two-digit chapter numbers up to 99; no excess leading zeros")
        for path in sorted(self.docs):
            if path.parent == parent and path.name not in {"README.md", "INDEX.md"} and path not in chapters:
                self.add(path, 1, "unnumbered-chapter", "Learning topic files must use NN-name.md numbering")
        index = self.docs.get(parent / "README.md")
        if index is None:
            self.add(parent, 1, "missing-readme", "Topic needs an unnumbered README.md")
            return
        reading = next((h for h in index.headings if h.level == 2 and h.title.casefold() in INDEX_NAMES), None)
        links = index.links
        if reading:
            end = next((h.line for h in index.headings if h.line > reading.line and h.level <= 2), len(index.text.splitlines()) + 1)
            links = self.section_links(index, reading, end)
        actual = []
        for link in links:
            target = self.local(index, link.href)
            if target and target[0].parent == parent and CHAPTER.match(target[0].name) and not link.image:
                actual.append(target[0])
        if actual != chapters:
            self.add(index.path, reading.line if reading else 1, "readme-chapters",
                     "Chapter list must contain every chapter once in order: " + ", ".join(p.name for p in chapters))

    def toc(self, doc):
        if len([h for h in doc.headings if h.level == 1]) != 1:
            self.add(doc.path, 1, "heading-count", "A learning chapter needs exactly one H1")
        contents = [h for h in doc.headings if h.level == 2 and h.title.casefold() in TOC_NAMES]
        if len(contents) != 1:
            self.add(doc.path, 1, "toc-count", "A chapter needs exactly one H2 contents section")
            return
        toc = contents[0]
        h1 = next((h for h in doc.headings if h.level == 1), None)
        if h1 is not None and h1.line > toc.line:
            self.add(doc.path, toc.line, "toc-position", "Contents must follow H1")
        body = [h for h in doc.headings if h.line > toc.line and h.level >= 2]
        if not any(h.level == 2 for h in body):
            self.add(doc.path, toc.line, "toc-empty", "Contents needs body sections to index")
        end = body[0].line if body else len(doc.text.splitlines()) + 1
        links = self.section_links(doc, toc, end)
        headings = {h.anchor: h for h in body}
        actual = []
        for link in links:
            target = self.local(doc, link.href)
            if target is None or target[0] != doc.path or target[1] not in headings:
                self.add(doc.path, link.line, "toc-target", "Contents must link to actual headings in this chapter")
                continue
            heading = headings[target[1]]
            actual.append(heading)
            if " ".join(link.label.split()).casefold() != " ".join(heading.title.split()).casefold():
                self.add(doc.path, link.line, "toc-label", f"Contents label must match heading: {heading.title}")
        if len({h.anchor for h in actual}) != len(actual) or [h.line for h in actual] != sorted(h.line for h in actual):
            self.add(doc.path, toc.line, "toc-order", "Contents links must be unique and follow heading order")
        missing = [h.title for h in body if h.level == 2 and h not in actual]
        if missing:
            self.add(doc.path, toc.line, "toc-missing-heading", "Missing H2 entries: " + ", ".join(missing))

    def top_level_paragraphs(self, doc):
        return [t for i, t in enumerate(doc.tokens) if t.type == "inline" and i > 0
                and doc.tokens[i - 1].type == "paragraph_open" and doc.tokens[i - 1].level == 0]

    def breadcrumbs(self, doc):
        paragraphs = self.top_level_paragraphs(doc)
        paragraph = paragraphs[0] if paragraphs else None
        h1 = next((h for h in doc.headings if h.level == 1), None)
        if paragraph is None or paragraph.map[0] != 0 or h1 is None or paragraph.map[1] > h1.line - 1:
            self.add(doc.path, 1, "breadcrumbs-position", "Put the ancestor breadcrumb paragraph before H1 on the first line")
            return
        current_dir = doc.path.parent.parent if doc.path.name == "README.md" else doc.path.parent
        ancestors = []
        cursor = current_dir
        while cursor.is_relative_to(self.root):
            index = cursor / "README.md"
            if index in self.docs:
                ancestors.append(index)
            if cursor == self.root:
                break
            cursor = cursor.parent
        expected = list(reversed(ancestors))
        links = inline_links(paragraph)
        actual = [self.local(doc, link.href) for link in links]
        if actual != [(p, "") for p in expected] or any(link.image for link in links):
            self.add(doc.path, 1, "breadcrumbs-ancestors", "Breadcrumb links must follow actual ancestor README pages from the handbook root")
        text = visible(paragraph.children)
        pieces = [s.strip() for s in text.split("→")]
        # The final crumb is plain text, not a link to the current page.
        tail = []
        for child in reversed(paragraph.children or []):
            if child.type in {"link_close", "image"}:
                break
            tail.append(child.content if child.type in {"text", "code_inline"} else "")
        plain_tail = "".join(reversed(tail)).split("→")[-1].strip()
        if len(pieces) != len(expected) + 1 or not pieces[-1] or plain_tail != h1.title:
            self.add(doc.path, 1, "breadcrumbs-current", "Use arrows and finish with the current H1 title as plain text")

    def neighbors(self, doc, previous, following):
        paragraphs = self.top_level_paragraphs(doc)
        last = paragraphs[-1] if paragraphs else None
        hr = [t for t in doc.tokens if t.type == "hr" and t.level == 0]
        if last is None or not hr or last.map[0] < hr[-1].map[1] or doc.tokens[-1].type != "paragraph_close":
            self.add(doc.path, len(doc.text.splitlines()), "neighbors-position", "Finish with chapter navigation after a horizontal separator")
            return
        expected = ([previous] if previous else []) + [doc.path.parent / "README.md"] + ([following] if following else [])
        actual = [self.local(doc, link.href) for link in inline_links(last)]
        if actual != [(p, "") for p in expected]:
            self.add(doc.path, last.map[0] + 1, "neighbors-targets", "Footer must link to existing previous/index/next pages in this topic, in order")
        text = visible(last.children)
        if text.count("←") != int(previous is not None) or text.count("→") != int(following is not None):
            self.add(doc.path, last.map[0] + 1, "neighbors-arrows", "Show arrows only for existing previous/next chapters")

    def compare(self, destination: Path, files: list[str], deleted: list[str]):
        destination = destination.resolve()
        if not destination.is_dir() or destination == self.root:
            raise ValueError("Comparison destination must be a different existing directory")
        if len(set(files + deleted)) != len(files + deleted):
            raise ValueError("Comparison paths must be unique and cannot be both copied and deleted")
        for name in files + deleted:
            path = Path(name)
            if path.is_absolute() or any(part in IGNORED for part in path.parts):
                raise ValueError(f"Unsafe comparison path: {name}")
            source = (self.root / path).resolve()
            target = (destination / path).resolve()
            if not source.is_relative_to(self.root) or not target.is_relative_to(destination):
                raise ValueError(f"Comparison path escapes its root: {name}")
            if name in deleted:
                if source.exists() or target.exists():
                    self.add(source, 1, "deleted-path-present", "Reviewed deleted path must be absent from both trees")
            else:
                try:
                    if not source.is_file() or not target.is_file():
                        self.add(source, 1, "compare-missing", "Selected file must exist in both trees")
                    elif source.read_bytes() != target.read_bytes():
                        self.add(source, 1, "content-mismatch", "Selected source and destination files differ")
                except OSError as exc:
                    self.add(source, 1, "read-error", str(exc))
        self.findings.sort(key=lambda f: (f.path, f.line, f.code, f.message))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    cli.add_argument("--scope", action="append", default=[], help="File/directory relative to --root; repeatable")
    cli.add_argument("--checks", default=",".join(sorted(CHECKS)), help="Comma-separated check names")
    cli.add_argument("--format", choices=["text", "json"], default="text")
    cli.add_argument("--compare-to", type=Path)
    cli.add_argument("--file", action="append", default=[], help="Exact relative file to compare; repeatable")
    cli.add_argument("--deleted", action="append", default=[], help="Reviewed deleted path to check in both trees")
    args = cli.parse_args(argv)
    if bool(args.compare_to) != bool(args.file or args.deleted):
        cli.error("--compare-to requires --file/--deleted, and comparison paths require --compare-to")
    try:
        checks = {value.strip() for value in args.checks.split(",") if value.strip()}
        if not checks:
            raise ValueError("Select at least one check")
        validator = Validator(args.root, checks, args.scope)
        validator.run()
        if args.compare_to:
            validator.compare(args.compare_to, args.file, args.deleted)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    counts = Counter(f.code for f in validator.findings)
    if args.format == "json":
        print(json.dumps({"root": str(validator.root), "files_checked": len(validator.selected),
                          "checks": sorted(checks), "error_count": len(validator.findings),
                          "counts": dict(sorted(counts.items())),
                          "findings": [asdict(f) for f in validator.findings]}, ensure_ascii=False, indent=2))
    else:
        for finding in validator.findings:
            print(f"{finding.path}:{finding.line}: {finding.code}: {finding.message}")
        print(f"Checked {len(validator.selected)} Markdown files; {len(validator.findings)} findings.")
    return 1 if validator.findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
