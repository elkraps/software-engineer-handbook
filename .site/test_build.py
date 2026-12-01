"""Regression checks for Markdown-to-website projection."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("site_builder", Path(__file__).with_name("build.py"))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class WebsiteProjectionTests(unittest.TestCase):
    def test_unicode_repeated_heading_ids_match_incoming_links(self):
        result = builder.project_markdown("# Тема\n\n## Механизм\n\nText.\n\n## Механизм\n")
        self.assertIn("## Механизм {#механизм}\n", result)
        self.assertIn("## Механизм {#механизм-1}\n", result)

    def test_readme_links_change_without_rewriting_fenced_examples(self):
        code = '```csharp\n// [Index](README.md)\nConsole.WriteLine("# Heading");\n```\n'
        result = builder.project_markdown("[Главная](../../README.md#тема)\n\n" + code)
        self.assertIn("[Главная](../../index.md#тема)", result)
        self.assertIn(code, result)

    def test_sidebar_toc_replaces_manual_list_but_keeps_its_anchor(self):
        result = builder.project_markdown("# Тема\n\n## Содержание\n\n- [Тело](#тело)\n\n## Тело\n\nText.\n")
        self.assertNotIn("- [Тело]", result)
        self.assertIn('<span id="содержание"></span>', result)
        self.assertIn("## Тело {#тело}", result)

    def test_root_navigation_excludes_tools_and_keeps_chapter_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for rel in ["README.md", "backend/README.md", "backend/02-second.md", "backend/01-first.md", "scripts/secret.md"]:
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("# " + p.stem + "\n")
            with patch.object(builder, "SOURCE", root):
                result = builder.navigation(root)
            rendered = str(result)
            self.assertNotIn("scripts", rendered)
            self.assertLess(rendered.index("01-first.md"), rendered.index("02-second.md"))


if __name__ == "__main__":
    unittest.main()
