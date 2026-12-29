# Contributing

This repo publishes `db.json`, a database that the MiSTer downloader reads. A script builds it from upstream sources and a GitHub Actions workflow runs the script every day. To add a core, you change the script, not `db.json`.

## What belongs here

Add a core if:

- It is a MiSTer core (an `.rbf` file) that is not in the main MiSTer distribution.
- The author publishes it somewhere a script can fetch it from without logging in: a GitHub release, a folder in a GitHub repo, or a public web page.
- The author allows redistribution, or at least publishes the files openly for people to download. If you aren't sure, ask them.

Don't add:

- Games, BIOS dumps, or any copyrighted files the author didn't publish themselves.
- Files from private or login-only locations.
- Cores that only exist as one-off builds with no stable place to download from.

## How the pieces fit together

| File | Purpose |
|------|---------|
| `scripts/build_db.py` | Downloads files from each source, hashes them, and writes `db.json`. |
| `db.json` | Generated output. The downloader reads this. |
| `.github/workflows/update.yml` | Runs the script daily at 05:17 UTC and commits `db.json` if it changed. |
| `README.md` | Lists the tracked cores and explains setup. |

Don't edit `db.json` by hand. The next scheduled run overwrites it.

## Adding a core

### 1. Find out how the author publishes files

Look at the upstream repo or page and pick the closest match:

| Upstream layout | Example in `build_db.py` | Approach |
|-----------------|--------------------------|----------|
| GitHub Releases with `.rbf` attached | z486 (nand2mario) | Call `gh_latest_release("owner/repo")` and loop over `rel["assets"]`. |
| `.rbf` files committed to a folder in the repo | ao486 Tetrium, Pentium PC | List the folder with the GitHub contents API: `https://api.github.com/repos/OWNER/REPO/contents/PATH`. Each item has a `download_url`. |
| Links on a web page | P2i Lab | Fetch the page and pull links out with a regex. |

Copy the section that matches and change it. Each core has its own commented block in the script, in the order they were added.

### 2. Pick destinations

All paths in `db.json` are relative to the root of the MiSTer SD card.

- Core files (`.rbf`) go in `CORE_DIR`, which is `_Unstable/_custom`.
- Support files go where the core looks for them, usually `games/<CoreName>/`. Boot ROMs, drivers and similar files go here. Check the core's README for the folder name.
- Only track support files that the author publishes. If users have to supply their own BIOS, leave it out and say so in the README section.

### 3. Make sure the file name has a date

The script keeps only the newest version of each core. It finds versions by matching file names against `<prefix>_<YYYYMMDD>.rbf`, for example `z486_20261228.rbf`. Everything before the date is the prefix, and files with the same prefix are treated as versions of one core.

- `Pentium-PC_ET6000-bender-beta_20261228.rbf` has the prefix `Pentium-PC_ET6000-bender-beta`.
- If a core publishes both a stable and an overclocked build, the names need to differ before the date (`ao486_TetriumDX_` and `ao486_TetriumDX_OC_`). Otherwise one build will replace the other.
- An `.rbf` without a date in its name isn't deduplicated. Every version the source lists will end up in `db.json`. If the upstream names have no date, talk to us in the pull request before adding it.

Files that aren't `.rbf` are left alone by this step.

### 4. Write the code

Use the existing helpers:

- `get(url)` downloads a URL and returns bytes. It sends a `GITHUB_TOKEN` to `api.github.com` only.
- `entry(path, url, data)` returns the `(path, {hash, size, url})` pair for a file. Add the result to the `files` dict.

A minimal block for a repo that commits `.rbf` files to `releases/`:

```python
# ═══════════════════════════════════════════════════════════════════════════════
# Example core (author): short description
# ═══════════════════════════════════════════════════════════════════════════════
EXAMPLE_REPO = "author/Example_MiSTer"
listing = json.loads(get(f"https://api.github.com/repos/{EXAMPLE_REPO}/contents/releases"))
rbfs = [i for i in listing if i["name"].endswith(".rbf") and i.get("download_url")]
if not rbfs:
    sys.exit("no Example rbf files found in releases/")
for item in rbfs:
    data = get(item["download_url"])
    k, v = entry(f"{CORE_DIR}/{item['name']}", item["download_url"], data)
    files[k] = v
```

Put your block above the "Keep only the latest dated RBF" section, since that section runs the deduplication and writes the file.

Guidelines:

- **Fail loudly when the source looks wrong.** If a page or folder has no matching files, call `sys.exit(...)`. A failed run leaves the old `db.json` in place and shows a red workflow. Quietly writing an empty list would make the downloader delete the core from everyone's card.
- **Verify checksums when upstream gives them.** The z486 block compares against the SHA-256 that GitHub reports. The P2i block checks the SHA-1 printed on the page. Do the same if the source offers anything.
- **Don't fail the whole run for an optional folder.** The Tetrium block wraps each folder listing in `try/except` and prints a warning, since some folders are extras. Do this only for optional files, never for the core `.rbf`.
- **Use `https://` download URLs that stay valid.** Prefer a permanent URL (release asset or a raw file on a branch name) over a temporary signed link.
- Add a line to the docstring at the top of the script listing the new core.

### 5. Test it locally

You need Python 3 and no extra packages.

```sh
export GITHUB_TOKEN=<a token from github.com/settings/tokens>   # optional, avoids API rate limits
python3 scripts/build_db.py
git diff --stat
```

The script prints the files it dropped during deduplication, then lists everything in `db.json`. Check that:

- Your new files appear with the paths you expect.
- Nothing from the other cores disappeared.
- Only `db.json` changed besides your source edits. The `timestamp` field is kept if the file list didn't change, so a small diff is normal.

Without a token, the GitHub API allows 60 requests an hour per IP address, which is enough for a few runs.

To check the result on a real MiSTer, point a test entry in `downloader.ini` at your fork's `db.json` URL (`DB_URL` defaults to this repo's URL, so set the `DB_URL` environment variable when you build to match your fork):

```sh
DB_URL=https://raw.githubusercontent.com/YOU/mister_update_neat/main/db.json python3 scripts/build_db.py
```

```ini
[test_custom]
db_url = https://raw.githubusercontent.com/YOU/mister_update_neat/main/db.json
```

### 6. Update the README

Add a section under "Cores tracked" using the same four lines as the existing entries:

```markdown
### Core name (author)
- **Source:** link to the upstream repo or page
- **Files:** the file name patterns you track
- **Destination:** the folders on the SD card
```

Add a short note if there is something users need to know, such as a BIOS they must provide themselves.

### 7. Open a pull request

- Change `scripts/build_db.py` and `README.md`. Including the regenerated `db.json` is fine but not required, since the workflow rebuilds it.
- In the description, link the upstream project and say where the author states that the files are free to redistribute (if they do).
- Mention anything unusual, like a core with no dated file names.

## Changing or removing a core

- **Upstream renamed a file or moved a folder:** update the matching block in `build_db.py`. If the run starts failing on `sys.exit`, this is the most likely reason.
- **Removing a core:** delete its block in `build_db.py` and its README section. On the next run the files leave `db.json` and the downloader removes them from users' cards.
- **Changing a destination folder:** the downloader removes files at the old path and downloads them again at the new one. Mention it in the pull request so users aren't surprised.

## How updates reach users

1. The workflow runs daily and runs `build_db.py`.
2. The script downloads every tracked file, computes an MD5 hash and size, and rebuilds `db.json`.
3. If the file list changed, the workflow commits `db.json` to `main`. If nothing changed, it makes no commit, except on Mondays, when it adds an empty "Weekly keepalive" commit. GitHub disables scheduled workflows in repos with no activity for 60 days, and this commit prevents that.
4. When users run `update_all` or the downloader, it fetches `db.json`, then downloads new files and removes files that are no longer listed.

You can trigger the workflow by hand from the Actions tab (`workflow_dispatch`) after merging a change.

## Troubleshooting

| Symptom | Likely cause |
|---------|--------------|
| `HTTP Error 403` from `api.github.com` | Rate limit. Set `GITHUB_TOKEN` and retry. |
| `no ... rbf ... found` | The upstream folder or page changed. Check the source in a browser. |
| `sha256 mismatch` / `SHA-1 ... not found on page` | The download was corrupted, or the author replaced a file without updating the checksum. Retry once. If it persists, tell the author. |
| Two builds of one core replace each other | Their file names have the same prefix before the date. See "Make sure the file name has a date". |
| Old version still listed | Its name doesn't match `<prefix>_<YYYYMMDD>.rbf`, or its prefix differs from the new one. |
