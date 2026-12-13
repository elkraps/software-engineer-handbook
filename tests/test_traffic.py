"""Observable SVG output checks for repository traffic."""

import importlib.util
import unittest
from pathlib import Path
from xml.etree import ElementTree

spec = importlib.util.spec_from_file_location(
    'traffic', Path(__file__).resolve().parents[1] / 'scripts/update_traffic.py')
traffic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(traffic)


class TrafficTests(unittest.TestCase):
    def test_empty_period_is_explicit_and_valid_xml(self):
        svg = traffic.render({'views': [], 'count': 0, 'uniques': 0}, [], '2026-12-12')
        ElementTree.fromstring(svg)
        self.assertIn('No views reported', svg)
        self.assertIn('0 views · 0 unique visitors', svg)

    def test_counts_and_untrusted_paths_are_rendered_as_text(self):
        svg = traffic.render(
            {'views': [{'timestamp': '2026-12-12T00:00:00Z', 'count': 4}],
             'count': 4, 'uniques': 2},
            [{'path': '/документ/<script>&', 'count': 4, 'uniques': 2}], '2026-12-12')
        root = ElementTree.fromstring(svg)
        text = ''.join(root.itertext())
        self.assertIn('/документ/<script>&', text)
        self.assertIn('4 views · 2 unique visitors', text)
        self.assertIn('4 / 2', text)
        self.assertNotIn('<script>', svg)

    def test_ranking_shows_five_titles_and_chart_has_area(self):
        svg = traffic.render(
            {'views': [{'timestamp': '2026-12-12T00:00:00Z', 'count': 4},
                       {'timestamp': '2026-12-13T00:00:00Z', 'count': 6}],
             'count': 10, 'uniques': 7},
            [{'path': f'/page-{i}', 'title': f'Document {i}', 'count': 10-i,
              'uniques': 1} for i in range(6)], '2026-12-13')
        ElementTree.fromstring(svg)
        self.assertIn('Document 4', svg)
        self.assertNotIn('Document 5', svg)
        self.assertIn('fill="url(#area)"', svg)
        self.assertNotIn('Daily peak', svg)


if __name__ == '__main__':
    unittest.main()
