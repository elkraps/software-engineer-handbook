"""Validate rendered local links and fragments independently of Markdown validation."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import tomllib
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE / ".build/site"
pages = {p.resolve(): BeautifulSoup(p.read_text(), "html.parser") for p in ROOT.rglob("*.html")}
config = tomllib.loads((HERE / ".build/zensical.toml").read_text())
base_path = urlsplit(config["project"]["site_url"]).path.rstrip("/")
errors = []
expected_pages = len(list((HERE / ".build/docs").rglob("*.md")))
content_pages = len([p for p in pages if p.name != "404.html"])
if expected_pages == 0 or content_pages != expected_pages:
    errors.append({"error": "rendered page count mismatch", "expected": expected_pages, "actual": content_pages})
links = 0
descriptions = {}
for source in (HERE / ".build/docs").rglob("*.md"):
    relative = source.relative_to(HERE / ".build/docs")
    target = (relative.with_suffix(".html") if relative.name == "index.md"
              else relative.with_suffix("") / "index.html")
    soup = pages.get((ROOT / target).resolve())
    if soup is None:
        errors.append({"page": str(target), "error": "missing rendered page"})
        continue
    frontmatter = source.read_text().split("---\n", 2)[1]
    metadata = {key: json.loads(value) for key, value in
                (line.split(": ", 1) for line in frontmatter.strip().splitlines())}
    expected_title = (metadata["title"] + " - " + config["project"]["site_name"]
                      if "title" in metadata else config["project"]["site_name"])
    if soup.title is None or soup.title.get_text().strip() != expected_title:
        errors.append({"page": str(target), "error": "incorrect page title", "expected": expected_title})
    description = soup.find("meta", attrs={"name": "description"})
    actual = description.get("content", "") if description else ""
    if not actual or actual != metadata["description"]:
        errors.append({"page": str(target), "error": "incorrect page description"})
    elif actual in descriptions:
        errors.append({"page": str(target), "error": "duplicate page description", "other": descriptions[actual]})
    else:
        descriptions[actual] = str(target)

for path, soup in pages.items():
    for tag in soup.select("a[href], img[src], script[src], link[href]"):
        href = tag.get("href", tag.get("src", ""))
        url = urlsplit(href)
        if url.scheme or url.netloc or not href:
            continue
        links += 1
        local_path = unquote(url.path)
        if local_path.startswith("/") and base_path:
            if local_path == base_path:
                local_path = "/"
            elif local_path.startswith(base_path + "/"):
                local_path = local_path[len(base_path):]
            else:
                errors.append({"page": str(path.relative_to(ROOT)), "href": href, "error": "outside project base path"})
                continue
        dest = ((ROOT / local_path.lstrip("/")) if local_path.startswith("/") else path.parent / local_path).resolve() if local_path else path
        if dest.is_dir():
            dest = dest / "index.html"
        if not dest.is_relative_to(ROOT.resolve()) or not dest.exists():
            errors.append({"page": str(path.relative_to(ROOT)), "href": href, "error": "missing target"})
        elif url.fragment and dest in pages and not pages[dest].find(id=unquote(url.fragment)):
            errors.append({"page": str(path.relative_to(ROOT)), "href": href, "error": "missing anchor"})
report = {"pages": len(pages), "links": links, "errors": errors}
(HERE / ".build/html-validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"pages": len(pages), "links": links, "errors": len(errors)}))
if errors:
    print(json.dumps(errors[:15], ensure_ascii=False, indent=2))
    raise SystemExit(1)
