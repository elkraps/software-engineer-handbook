import tempfile
import unittest
from pathlib import Path

from build import chapter, contents, normalize_diagram, walk


class BookTests(unittest.TestCase):
    def test_cross_chapter_link_targets_repeated_heading(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            a, b = Path("a.md"), Path("b.md")
            (root / a).write_text("# A\n\n[Ссылка](b.md#пример-1)")
            (root / b).write_text("# B\n\n## Пример\n\n## Пример")
            links, anchors = set(), set()
            for path in (a, b):
                chapter(path, root, {a: "a", b: "b"}, str.lower, {}, links, anchors)
            self.assertEqual(len(links), 1)
            self.assertTrue(links <= anchors)
            self.assertEqual(len(anchors), 4)

    def test_note_moves_outside_its_own_state(self):
        source = 'stateDiagram-v2\nstate "A" as A {\n  note right of A\n    текст\n  end note\n}'
        self.assertEqual(normalize_diagram(source),
                         'stateDiagram-v2\nstate "A" as A\n  note right of A\n    текст\n  end note')

    def test_flowchart_label_with_parentheses(self):
        self.assertEqual(normalize_diagram('flowchart TD\nA[O(n)]'), 'flowchart TD\nA["O(n)"]')

    def test_numbering_restarts_and_overview_belongs_to_parent(self):
        tree = contents([{"Обзор": "index.md"}, {"A": [
            {"Обзор": "a/index.md"}, {"01. X": "a/x.md"}, {"02. Y": "a/y.md"}]},
            {"B": [{"01. X": "b/x.md"}]}], lambda path: path.stem)
        self.assertEqual([(e.title, depth) for e, depth in walk(tree)], [
            ("Справочник", 1), ("1. A", 1), ("1.1. x", 2), ("1.2. y", 2),
            ("2. B", 1), ("2.1. x", 2)])
        self.assertEqual(tree[1].path, Path("a/README.md"))
        self.assertIsNone(tree[2].path)
