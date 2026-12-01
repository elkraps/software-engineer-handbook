"""Behavioral tests for a read-only handbook validator; no network required."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'scripts/validate_handbook.py'
spec = importlib.util.spec_from_file_location('handbook_validator', MODULE)
v = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = v
spec.loader.exec_module(v)


class HandbookValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'source'
        self.root.mkdir()
        self.write('README.md', '# Handbook\n')
        self.topic(['01-one.md'])

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def topic(self, names, folder='backend'):
        links = '\n'.join(f'- [{name}]({name})' for name in names)
        depth = len(Path(folder).parts)
        home = '../' * depth + 'README.md'
        self.write(folder + '/README.md', f'[Главная]({home}) → Topic\n\n# Topic\n\n## Порядок чтения\n\n{links}\n')
        for i, name in enumerate(names):
            footer = []
            if i:
                footer.append(f'← [Previous]({names[i-1]})')
            footer.append('[Оглавление раздела](README.md)')
            if i + 1 < len(names):
                footer.append(f'[Next]({names[i+1]}) →')
            self.write(folder + '/' + name,
                f'[Главная]({home}) → [Topic](README.md) → One\n\n# One\n\n> Purpose.\n\n'
                '## Содержание\n\n- [Механизм](#механизм)\n\n## Механизм\n\nExplanation.\n\n---\n\n' + ' · '.join(footer) + '\n')

    def change(self, name, old, new):
        p = self.root / name
        text = p.read_text()
        self.assertIn(old, text)
        p.write_text(text.replace(old, new))

    def check(self, checks=None, scopes=None):
        return v.Validator(self.root, checks, scopes).run()

    def codes(self, checks=None, scopes=None):
        return {f.code for f in self.check(checks, scopes)}

    def test_ignores_generated_website_markdown(self):
        self.write('.site/.build/docs/README.md', '# Generated\n\n[Missing](absent.md)\n')
        self.assertEqual([], self.check())

    def test_complete_note_without_sources_is_valid(self):
        self.assertEqual([], self.check())

    def test_ignores_fake_links_and_headings_in_fenced_inline_and_indented_code(self):
        p = self.root / 'backend/01-one.md'
        p.write_text(p.read_text().replace('Explanation.', '''`handlers[0]()` and `[fake](absent.md)`.

```python
items[0]()
[fake](absent.md)
## Fake heading
```

    [also fake](absent.md)
'''))
        self.assertEqual([], self.check())

    def test_reference_style_links_validate_files_and_anchors(self):
        self.change('backend/01-one.md', 'Explanation.', '[Reference][ref]\n\n[ref]: 01-one.md#нет-якоря')
        self.assertIn('missing-anchor', self.codes({'links'}))
        self.change('backend/01-one.md', '01-one.md#нет-якоря', 'missing.md')
        self.assertIn('missing-file', self.codes({'links'}))

    def test_unicode_duplicate_heading_and_inline_generic_anchors(self):
        self.change('backend/01-one.md', 'Explanation.', '''[First](#повтор), [Second](#повтор-1), [Generic](#taskt), [HTML](#manual).

### Повтор

First.

### Повтор

Second.

### `Task<T>`

Generic.

<a id="manual"></a>''')
        self.assertEqual([], self.check())

    def test_anchor_suffixes_do_not_collide_with_explicit_suffix_heading(self):
        self.change('backend/01-one.md', 'Explanation.', '[Anchor](#a-2)\n\n### A\n\n### A-1\n\n### A\n')
        self.assertEqual([], self.check({'links'}))

    def test_missing_local_image_is_reported_but_remote_urls_are_not_fetched(self):
        self.change('backend/01-one.md', 'Explanation.', '![Alt](missing.png) [Remote](https://example.invalid/a)')
        self.assertEqual({'missing-file'}, self.codes({'links'}))

    def test_percent_encoded_paths_and_fragments_resolve(self):
        self.write('данные файл.md', '# Тест\n')
        self.change('backend/01-one.md', 'Explanation.', '[Data](../%D0%B4%D0%B0%D0%BD%D0%BD%D1%8B%D0%B5%20%D1%84%D0%B0%D0%B9%D0%BB.md#%D1%82%D0%B5%D1%81%D1%82)')
        self.assertEqual([], self.check({'links'}))

    def test_fences_handle_tildes_four_backticks_and_blockquotes(self):
        self.change('backend/01-one.md', 'Explanation.', '~~~~text\n~~~\n~~~~\n\n````markdown\n```\n````\n\n> ~~~text\n> literal\n> ~~~\n')
        self.assertEqual([], self.check({'fences'}))
        self.write('bad.md', '~~~python\nx = 1\n')
        self.assertIn('unclosed-fence', self.codes({'fences'}))

    def test_single_opening_fence_is_unclosed(self):
        self.write('bad.md', '```\n')
        self.assertIn('unclosed-fence', self.codes({'fences'}))

    def test_numbering_requires_start_one_continuity_and_unique_numbers(self):
        self.topic(['01-one.md', '03-three.md', '03-other.md'])
        codes = self.codes({'numbering'})
        self.assertIn('numbering-gap', codes)
        self.assertIn('duplicate-number', codes)

    def test_zero_chapter_and_excess_leading_zero_are_invalid(self):
        self.topic(['00-preface.md', '001-one.md'])
        codes = self.codes({'numbering'})
        self.assertIn('numbering-gap', codes)
        self.assertIn('number-format', codes)

    def test_unnumbered_topic_appendix_is_reported(self):
        self.write('backend/database-01-example.md', '# Example\n')
        self.assertIn('unnumbered-chapter', self.codes({'numbering'}))

    def test_readme_chapter_list_requires_correct_order_and_completeness(self):
        self.topic(['01-one.md', '02-two.md'])
        self.change('backend/README.md', '- [01-one.md](01-one.md)\n- [02-two.md](02-two.md)', '- [02-two.md](02-two.md)\n- [01-one.md](01-one.md)')
        self.assertIn('readme-chapters', self.codes({'numbering'}))

    def test_readme_secondary_concept_links_do_not_duplicate_reading_list(self):
        p = self.root / 'backend/README.md'
        p.write_text(p.read_text() + '\n## Concept index\n\n[One again](01-one.md)\n')
        self.assertEqual([], self.check())

    def test_toc_requires_existing_headings_correct_labels_and_order(self):
        self.change('backend/01-one.md', '## Механизм\n', '## Механизм\n\nText.\n\n## Ограничения\n')
        self.assertIn('toc-missing-heading', self.codes({'toc'}))
        self.change('backend/01-one.md', '- [Механизм](#механизм)', '- [Ограничения](#ограничения)\n- [Other label](#механизм)')
        self.assertTrue({'toc-label', 'toc-order'}.issubset(self.codes({'toc'})))

    def test_toc_may_include_ordered_subheadings_without_requiring_all_subheadings(self):
        self.change('backend/01-one.md', '- [Механизм](#механизм)', '- [Механизм](#механизм)\n  - [Пример](#пример)')
        self.change('backend/01-one.md', 'Explanation.', '### Пример\n\nExample.\n\n### Детали\n\nDetails.')
        self.assertEqual([], self.check())

    def test_breadcrumbs_require_real_ancestors_before_h1_and_plain_current_title(self):
        self.change('backend/01-one.md', '→ One\n', '→ [One](01-one.md)\n')
        self.assertIn('breadcrumbs-current', self.codes({'breadcrumbs'}))
        self.change('backend/01-one.md', '[Главная](../README.md)', '[Главная](README.md)')
        self.assertIn('breadcrumbs-ancestors', self.codes({'breadcrumbs'}))

    def test_all_first_middle_last_neighbors_are_checked(self):
        self.topic(['01-one.md', '02-two.md', '03-three.md'])
        self.assertEqual([], self.check())
        self.change('backend/02-two.md', '← [Previous](01-one.md)', '← [Previous](03-three.md)')
        self.assertIn('neighbors-targets', self.codes({'neighbors'}))

    def test_single_chapter_cannot_have_phantom_arrows(self):
        self.change('backend/01-one.md', '[Оглавление раздела](README.md)\n', '← [Оглавление раздела](README.md) →\n')
        self.assertIn('neighbors-arrows', self.codes({'neighbors'}))

    def test_csharp_in_general_chapter_is_rejected_but_language_example_is_allowed(self):
        self.change('backend/01-one.md', 'Explanation.', '```csharp\nvar x = 1;\n```')
        self.assertIn('language-specific-code', self.codes({'language'}))
        self.topic(['01-one.md'], 'languages/csharp-dotnet/cache')
        self.change('languages/csharp-dotnet/cache/01-one.md', 'Explanation.', '```cs\nvar x = 1;\n```')
        self.assertEqual([], self.check({'language'}, ['languages']))

    def test_scope_limits_content_checks_but_checks_sibling_numbering(self):
        self.write('other.md', '[Broken](absent.md)')
        self.assertEqual([], self.check({'links'}, ['backend/01-one.md']))
        self.topic(['01-one.md', '03-three.md'])
        self.assertIn('numbering-gap', self.codes({'numbering'}, ['backend/01-one.md']))

    def test_scope_and_links_cannot_escape_root_or_follow_external_symlinks(self):
        with self.assertRaises(ValueError):
            v.Validator(self.root, scopes=['..'])
        outside = Path(self.tmp.name) / 'private.md'
        outside.write_text('# Private\n')
        (self.root / 'secret.md').symlink_to(outside)
        self.change('backend/01-one.md', 'Explanation.', '[Secret](../secret.md)')
        self.assertIn('link-outside-root', self.codes({'links'}))
        self.assertIn('path-outside-root', self.codes({'links'}))

    def test_explicit_comparison_checks_content_and_reviewed_deletions(self):
        destination = Path(self.tmp.name) / 'destination'
        destination.mkdir()
        source = self.write('asset.txt', 'same')
        (destination / 'asset.txt').write_text('same')
        validator = v.Validator(self.root)
        validator.run()
        validator.compare(destination, ['asset.txt'], ['old.md'])
        self.assertEqual([], validator.findings)
        (destination / 'asset.txt').write_text('different')
        (destination / 'old.md').write_text('not deleted')
        validator.compare(destination, ['asset.txt'], ['old.md'])
        self.assertTrue({'content-mismatch', 'deleted-path-present'}.issubset({x.code for x in validator.findings}))
        with self.assertRaises(ValueError):
            validator.compare(destination, ['../private.md'], [])
        self.assertEqual('same', source.read_text())

    def test_validation_does_not_modify_files(self):
        def snapshot():
            return {p: hashlib.sha256(p.read_bytes()).digest() for p in self.root.rglob('*') if p.is_file()}
        before = snapshot()
        self.check()
        self.assertEqual(before, snapshot())

    def test_cli_json_and_exit_codes(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(0, v.main(['--root', str(self.root), '--format', 'json']))
        self.assertEqual(0, json.loads(output.getvalue())['error_count'])
        self.write('bad.md', '[Broken](missing.md)')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, v.main(['--root', str(self.root), '--checks', 'links']))
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                v.main(['--root', str(self.root), '--checks', 'unknown'])
        self.assertEqual(2, exc.exception.code)

    def test_unpadded_chapter_is_not_silently_skipped(self):
        self.topic(['1-one.md'])
        self.assertIn('number-format', self.codes({'numbering'}))

    def test_topic_with_only_unnumbered_chapters_is_invalid(self):
        (self.root / 'backend/01-one.md').rename(self.root / 'backend/one.md')
        self.assertIn('unnumbered-chapter', self.codes({'numbering'}))

    def test_html_links_and_images_are_checked(self):
        self.change('backend/01-one.md', 'Explanation.', '<a href="missing.md">Page</a> <img src="missing.png">')
        findings = self.check({'links'})
        self.assertEqual(2, len([f for f in findings if f.code == 'missing-file']))

    def test_comparison_rejects_ambiguous_copy_and_delete(self):
        target = Path(self.tmp.name) / 'target'
        target.mkdir()
        validator = v.Validator(self.root)
        with self.assertRaises(ValueError):
            validator.compare(target, ['one.md'], ['one.md'])

    def test_contents_cannot_be_empty(self):
        self.change('backend/01-one.md', '## Механизм', 'Механизм')
        self.assertIn('toc-empty', self.codes({'toc'}))

    def test_root_home_page_is_required(self):
        (self.root / 'README.md').unlink()
        self.assertIn('missing-home', self.codes())

    def test_strikethrough_formatting_does_not_change_visible_heading(self):
        self.change('backend/01-one.md', '## Механизм', '## ~~Механизм~~')
        self.assertEqual([], self.check())

    def test_missing_topic_readme_is_a_numbering_error(self):
        (self.root / 'backend/README.md').unlink()
        self.assertIn('missing-readme', self.codes({'numbering'}))

    def test_scope_selecting_no_markdown_is_not_success(self):
        self.write('asset.txt', 'asset')
        self.assertIn('empty-scope', self.codes({'links'}, ['asset.txt']))

    def test_cli_requires_explicit_comparison_file_set(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                v.main(['--root', str(self.root), '--compare-to', str(self.root.parent)])
        self.assertEqual(2, exc.exception.code)

    def test_empty_root_is_not_success(self):
        empty = Path(self.tmp.name) / 'empty'
        empty.mkdir()
        self.assertEqual({'empty-root'}, {f.code for f in v.Validator(empty).run()})


if __name__ == '__main__':
    unittest.main()
