#!/usr/bin/env python3
"""Build db.json (MiSTer downloader database) for custom cores.

Currently tracks:
  - z486 (nand2mario) + P2i Lab overclocked variants
  - ao486 TetriumDX/SX (ZbuntowanyKamulec) — Tetris in a custom ao486 core
"""
import hashlib, json, os, re, sys, time, urllib.request

DB_ID = "z486_custom"
DB_URL = os.environ.get("DB_URL", "https://raw.githubusercontent.com/kronicd/mister_update_neat/main/db.json")
CORE_DIR = "_Unstable/_custom"


def get(url, headers=None):
    h = {"User-Agent": "mister-custom-db-builder"}
    h.update(headers or {})
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        h["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=120) as r:
        return r.read()


def entry(path, url, data):
    return path, {"hash": hashlib.md5(data).hexdigest(), "size": len(data), "url": url}


def gh_latest_release(owner_repo):
    """Fetch the latest GitHub release for owner/repo."""
    url = f"https://api.github.com/repos/{owner_repo}/releases/latest"
    return json.loads(get(url))


files = {}

# ═══════════════════════════════════════════════════════════════════════════════
# z486 (nand2mario): core RBF + boot ROMs from the latest GitHub release
# ═══════════════════════════════════════════════════════════════════════════════
ROM_DIR_Z486 = "games/Z486"
rel = gh_latest_release("nand2mario/z486_MiSTer")
for a in rel["assets"]:
    name = a["name"]
    if name.endswith(".rbf"):
        dest = f"{CORE_DIR}/{name}"
    elif name in ("boot0.rom", "boot1.rom"):
        dest = f"{ROM_DIR_Z486}/{name}"
    else:
        continue
    data = get(a["browser_download_url"])
    if a.get("digest", "").startswith("sha256:") and \
            hashlib.sha256(data).hexdigest() != a["digest"][7:]:
        sys.exit(f"sha256 mismatch for {name}")
    k, v = entry(dest, a["browser_download_url"], data)
    files[k] = v

# P2i Lab: z486dx2k and z486fast cores, linked from the project page
P2I_PAGE = "https://p2i-lab.com/486/"
html = get(P2I_PAGE).decode("utf-8", "replace")
links = sorted(set(re.findall(r'href="(files/z486[A-Za-z0-9]*_\d+\.rbf)"', html)))
if not links:
    sys.exit("no P2i Lab rbf links found on page")
for rel_link in links:
    url = P2I_PAGE + rel_link
    data = get(url)
    sha1 = hashlib.sha1(data).hexdigest()
    if sha1 not in html:
        sys.exit(f"SHA-1 {sha1} of {rel_link} not found on page")
    k, v = entry(f"{CORE_DIR}/{os.path.basename(rel_link)}", url, data)
    files[k] = v

# ═══════════════════════════════════════════════════════════════════════════════
# ao486 TetriumDX/SX (ZbuntowanyKamulec): Tetris in a custom ao486 core
# Tracks latest RBFs from releases/stable/ and releases/oc/ plus boot ROMs
# and Windows drivers from releases/drv/
# ═══════════════════════════════════════════════════════════════════════════════
TETRIUM_REPO = "ZbuntowanyKamulec/ao486_TetriumDX_MiSTer"
TETRIUM_API = f"https://api.github.com/repos/{TETRIUM_REPO}/contents/releases"
ROM_DIR_TETRIUM = "games/AO486"  # Tetrium uses the ao486 games dir

# Fetch the releases directory tree from GitHub
for subdir in ("stable", "oc", "drv", ""):
    path = f"releases/{subdir}" if subdir else "releases"
    api_url = f"https://api.github.com/repos/{TETRIUM_REPO}/contents/{path}"
    try:
        listing = json.loads(get(api_url))
    except Exception as e:
        print(f"  Warning: could not list {path}: {e}", file=sys.stderr)
        continue
    if not isinstance(listing, list):
        continue
    for item in listing:
        name = item["name"]
        dl_url = item.get("download_url")
        if not dl_url:
            continue
        # Determine destination based on file type
        if name.endswith(".rbf"):
            dest = f"{CORE_DIR}/{name}"
        elif name in ("boot0.rom", "boot1.rom", "boot1_opensource.rom"):
            dest = f"{ROM_DIR_TETRIUM}/{name}"
        elif name.endswith((".DRV", ".INF", ".exe", ".inf")):
            dest = f"{ROM_DIR_TETRIUM}/drv/{name}"
        else:
            continue
        data = get(dl_url)
        k, v = entry(dest, dl_url, data)
        files[k] = v

# ═══════════════════════════════════════════════════════════════════════════════
# Generate folder entries and write db.json
# ═══════════════════════════════════════════════════════════════════════════════
folders = {}
for p in files:
    parts = p.split("/")[:-1]
    for i in range(1, len(parts) + 1):
        folders["/".join(parts[:i])] = {}

db = {
    "db_id": DB_ID,
    "db_url": DB_URL,
    "v": 1,
    "base_files_url": "",
    "files": dict(sorted(files.items())),
    "folders": dict(sorted(folders.items())),
    "timestamp": int(time.time()),
}

# Keep the old timestamp when nothing changed, so scheduled runs produce no commit.
try:
    old = json.load(open("db.json"))
    if all(old.get(k) == db[k] for k in ("files", "folders", "db_url")):
        db["timestamp"] = old["timestamp"]
except FileNotFoundError:
    pass

with open("db.json", "w") as f:
    json.dump(db, f, indent=1, sort_keys=False)
    f.write("\n")
print("\n".join(files))
