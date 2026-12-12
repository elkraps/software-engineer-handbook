"""Render GitHub repository traffic as a standalone SVG using the standard library."""

import json
import os
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

OUTPUT = Path(__file__).resolve().parents[1] / 'assets' / 'traffic.svg'


def fetch(repository, endpoint, token):
    request = Request(
        f'https://api.github.com/repos/{repository}/traffic/{endpoint}',
        headers={'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json',
                 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'handbook-traffic'},
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def render(views, paths, updated, pending=False):
    days = views['views']
    maximum = max((day['count'] for day in days), default=0) or 1
    height = 500 + 54 * max(1, min(len(paths), 10))
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Repository traffic · last 14 days</title>',
             '<desc id="desc">Daily repository views and top pages. GitHub Pages visits are excluded.</desc>',
             '<rect x="1" y="1" width="958" height="' + str(height-2) + '" rx="18" fill="#0d1117" stroke="#30363d"/>',
             '<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif" fill="#e6edf3">']

    def text(x, y, value, size=15, color='#e6edf3', weight=400, anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{escape(str(value))}</text>')

    def line(x1, y1, x2, y2):
        parts.append(f'<path d="M{x1} {y1}H{x2}" fill="none" stroke="#21262d"/>')

    text(36, 46, 'Repository traffic', 24, weight=600)
    parts.append('<rect x="780" y="23" width="144" height="32" rx="16" fill="#161b22" stroke="#30363d"/>')
    text(852, 44, 'Last 14 days', 13, '#9da7b3', anchor='middle')
    text(36, 72, 'How readers explore the handbook on GitHub', 14, '#9da7b3')
    for x, label, value, color in (
        (36, 'Views', views['count'], '#79b8ff'),
        (340, 'Unique visitors', views['uniques'], '#56d4bd'),
        (644, 'Daily peak', max((d['count'] for d in days), default=0), '#e6edf3'),
    ):
        text(x, 116, label, 13, '#9da7b3')
        text(x, 160, '—' if pending else f'{value:,}', 36, color, 600)
    line(36, 184, 924, 184)
    text(36, 218, 'Daily views', 16, weight=600)
    if pending:
        text(36, 290, 'Awaiting the first traffic update', 21, weight=500)
        text(36, 319, 'Statistics will appear after collection is configured.', 14, '#9da7b3')
    elif days:
        for fraction in (0, 0.5, 1):
            y = 370 - fraction * 120
            line(68, y, 924, y)
            text(52, y+4, f'{maximum*fraction:g}', 11, '#9da7b3', anchor='end')
        step = 840 / len(days)
        for i, day in enumerate(days):
            bar_height = day['count'] / maximum * 120
            x = 76 + i * step
            width = min(36, step * 0.6)
            parts.append(f'<rect x="{x:.1f}" y="{370-bar_height:.1f}" width="{width:.1f}" height="{bar_height:.1f}" rx="4" fill="#79b8ff"><title>{escape(day["timestamp"][:10])}: {day["count"]} views</title></rect>')
            if len(days) <= 7 or i % 2 == 0 or i == len(days)-1:
                text(x+width/2, 395, day['timestamp'][5:10], 11, '#9da7b3', anchor='middle')
    else:
        text(36, 302, 'No views reported in this period.', 16, '#9da7b3')
    line(36, 420, 924, 420)
    text(36, 455, 'Popular pages', 17, weight=600)
    text(924, 455, 'Views / visitors', 12, '#9da7b3', anchor='end')
    path_max = max((item['count'] for item in paths[:10]), default=0) or 1
    for i, item in enumerate(paths[:10]):
        y = 490 + i * 54
        label = item['path']
        if len(label) > 82:
            label = label[:79] + '…'
        text(36, y, label, 13)
        text(924, y, f"{item['count']:,} / {item['uniques']:,}", 13, '#9da7b3', anchor='end')
        parts.append(f'<rect x="36" y="{y+10}" width="888" height="4" rx="2" fill="#21262d"/>')
        parts.append(f'<rect x="36" y="{y+10}" width="{888*item["count"]/path_max:.1f}" height="4" rx="2" fill="#56d4bd"/>')
    if not paths:
        text(36, 493, 'No statistics collected yet.' if pending else 'No popular pages reported.', 14, '#9da7b3')
    text(36, height-22, 'GitHub repository only; excludes GitHub Pages', 11, '#9da7b3')
    text(924, height-22, 'Not collected yet' if pending else f'Updated {updated} UTC', 11, '#9da7b3', anchor='end')
    # Preserve a concise accessible summary independently of the visual layout.
    summary = 'Traffic collection pending.' if pending else f"{views['count']} views · {views['uniques']} unique visitors"
    parts.append(f'<desc>{escape(summary)}</desc></g></svg>')
    return '\n'.join(parts) + '\n'


def main():
    repository = os.environ['GITHUB_REPOSITORY']
    token = os.environ['TRAFFIC_TOKEN']
    views = fetch(repository, 'views', token)
    paths = fetch(repository, 'popular/paths', token)
    svg = render(views, paths, datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M'))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding='utf-8')


if __name__ == '__main__':
    main()
