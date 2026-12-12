# Repository traffic chart

The `Update repository traffic` workflow fetches the last 14 days of repository views and the top 10 popular paths from GitHub's Traffic API. It renders `assets/traffic.svg` for the main README. It does not collect GitHub Pages traffic or retain historical snapshots.

## Setup

1. Create a fine-grained personal access token for this repository only, with **Administration: Read-only** repository permission. The token owner must have access to repository traffic.
2. In **Settings → Secrets and variables → Actions**, create the repository secret `TRAFFIC_TOKEN` with that token. Never commit the token or put it in an issue.
3. Commit and push the workflow, script and SVG, then run **Actions → Update repository traffic → Run workflow** on `main`.
4. Confirm the run succeeds and the placeholder is replaced with real statistics. Subsequent runs are scheduled daily at 04:23 UTC; GitHub may delay scheduled jobs.

The built-in `GITHUB_TOKEN` commits the SVG with `contents: write`; the separate `TRAFFIC_TOKEN` only reads analytics. Branch rules must permit the workflow to push its chart commit. If they prohibit direct pushes, the commit step will fail and that policy needs a separate integration decision.

A failed API request fails the job without replacing the previous chart with zeros. The SVG displays its update time so stale data remains identifiable. Rotate the secret when the token expires. GitHub's unique-visitor counts are used as returned; daily unique counts are not summed.

Reference: [GitHub Traffic API](https://docs.github.com/en/rest/metrics/traffic).
