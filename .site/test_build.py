"""Regression checks for Markdown-to-website projection."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("site_builder", Path(__file__).with_name("build.py"))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class WebsiteProjectionTests(unittest.TestCase):
    def metadata(self, text):
        frontmatter = text.split("---\n", 2)[1]
        return {key: json.loads(value) for key, value in
                (line.split(": ", 1) for line in frontmatter.strip().splitlines())}

    def test_page_title_preserves_generic_type_and_full_heading(self):
        result = builder.project_markdown(
            "[Главная](README.md) → Коллекции\n\n"
            "# Массивы и `List<T>`: capacity и копирование\n\n"
            "> Резерв и **поверхностные** копии.\n")
        meta = self.metadata(result)
        self.assertEqual(meta["title"], "Массивы и List<T>: capacity и копирование")
        self.assertIn("Резерв и поверхностные копии.", meta["description"])
        self.assertNotIn("Главная", meta["description"])

    def test_description_uses_intro_and_not_code_or_toc(self):
        result = builder.project_markdown(
            "# Очередь\n\n> Чтение через `TryDequeue` и [FIFO](queue.md).\n\n"
            "## Содержание\n\n- [Код](#код)\n\n## Код\n\n"
            "```text\n# Fake title\nsecret text\n```\n")
        meta = self.metadata(result)
        self.assertEqual(meta["title"], "Очередь")
        self.assertEqual(meta["description"], "Очередь. Чтение через TryDequeue и FIFO.")

    def test_description_falls_back_to_section_headings(self):
        result = builder.project_markdown(
            "# Графы\n\n## Содержание\n\n- [BFS](#bfs)\n\n"
            "## BFS\n\n## DFS\n\n## См. также\n")
        self.assertEqual(self.metadata(result)["description"], "Графы. BFS; DFS.")

    def test_description_is_bounded_and_quotes_round_trip(self):
        intro = 'Описание "ключей": ' + "длинное слово " * 40
        result = builder.project_markdown("# Словарь\n\n" + intro + "\n")
        description = self.metadata(result)["description"]
        self.assertIn('Описание "ключей":', description)
        self.assertLessEqual(len(description), 180)
        self.assertTrue(description.endswith("…"))

    def test_html_homepage_uses_its_heading_and_intro(self):
        result = builder.project_markdown(
            '<div align="center">\n\n<h1>Handbook</h1>\n\n'
            '<p>Про C# &amp; .NET.<br>От типов до API.</p>\n\n</div>\n')
        self.assertEqual(self.metadata(result), {
            "title": "Handbook", "description": "Handbook. Про C# & .NET. От типов до API."})

    def test_homepage_does_not_repeat_site_name_in_title(self):
        result = builder.project_markdown(
            "# Handbook\n\nКонспекты.\n", Path("README.md"))
        self.assertEqual(self.metadata(result), {
            "title": "Главная", "description": "Handbook. Конспекты."})

    def test_dotnet_descriptions_distinguish_platform_from_general_theory(self):
        text = "# Кеширование\n\nСтратегии и ограничения.\n"
        general = builder.page_metadata(text, Path("backend/caching/README.md"))
        dotnet = builder.page_metadata(text, Path("languages/csharp-dotnet/caching/README.md"))
        self.assertNotEqual(general["description"], dotnet["description"])
        self.assertIn("C#/.NET", dotnet["description"])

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
            for rel in ["README.md", "backend/README.md", "backend/02-second.md", "backend/01-first.md", "fintech/README.md", "fintech/01-money.md", "scripts/secret.md"]:
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("# " + p.stem + "\n")
            with patch.object(builder, "SOURCE", root):
                result = builder.navigation(root)
            rendered = str(result)
            self.assertNotIn("scripts", rendered)
            self.assertIn("fintech/01-money.md", rendered)
            self.assertLess(rendered.index("01-first.md"), rendered.index("02-second.md"))


if __name__ == "__main__":
    unittest.main()
