#!/usr/bin/env python3
"""Build db.json (MiSTer downloader database) for custom cores.

Currently tracks:
  - z486 (nand2mario) + P2i Lab overclocked variants
  - ao486 TetriumDX/SX (ZbuntowanyKamulec) — Tetris in a custom ao486 core
  - ao486 TetriumDX 15 kHz variant (rtype-cpu)
  - z486 eXoDOS/eXoWin3x variants (flynnsbit)
  - Pentium PC (MiSTer-devel) — Pentium-PC_YYYYMMDD.rbf, plus a
    SHA-1-pinned AWE32 wave ROM (boot2.rom) linked from third-party mirrors

Only the latest dated RBF for each core prefix is kept. When a newer
version appears, the old one disappears from db.json and the MiSTer
downloader removes it on the next update_all run.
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


def keep_latest_rbfs(file_dict):
    """From a dict of path->entry, keep only the newest dated RBF per core prefix.

    e.g. from ao486_TetriumDX_20261211.rbf and ao486_TetriumDX_20261220.rbf,
    only the 20261220 version survives. Non-RBF files pass through unchanged.
    """
    # Group RBFs by prefix (everything before the _YYYYMMDD date)
    rbf_groups = {}  # prefix -> [(date_str, path, entry)]
    non_rbfs = {}

    for path, ent in file_dict.items():
        fname = os.path.basename(path)
        m = re.match(r'^(.+?)_(\d{8})\.rbf$', fname)
        if m:
            prefix, date = m.group(1), m.group(2)
            rbf_groups.setdefault(prefix, []).append((date, path, ent))
        else:
            non_rbfs[path] = ent

    # Keep only the latest date for each prefix
    result = dict(non_rbfs)
    for prefix, versions in rbf_groups.items():
        versions.sort(key=lambda x: x[0], reverse=True)
        latest_date, latest_path, latest_ent = versions[0]
        result[latest_path] = latest_ent
        if len(versions) > 1:
            kept = os.path.basename(latest_path)
            dropped = [os.path.basename(p) for _, p, _ in versions[1:]]
            print(f"  {prefix}: keeping {kept}, dropping {', '.join(dropped)}")

    return result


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
ROM_DIR_TETRIUM = "games/AO486"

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
# Pentium PC (MiSTer-devel, formerly bender65816/Pentium-PC_MiSTer)
# RBFs are committed to releases/ on main (no GitHub Releases are used).
# No boot ROMs are published; users supply their own boot0.rom/boot1.rom.
# ═══════════════════════════════════════════════════════════════════════════════
PENTIUM_REPO = "MiSTer-devel/Pentium-PC_MiSTer"
listing = json.loads(get(f"https://api.github.com/repos/{PENTIUM_REPO}/contents/releases"))
pentium_rbfs = [i for i in listing if i["name"].endswith(".rbf") and i.get("download_url")]
if not pentium_rbfs:
    sys.exit("no Pentium-PC rbf files found in releases/")
for item in pentium_rbfs:
    data = get(item["download_url"])
    k, v = entry(f"{CORE_DIR}/{item['name']}", item["download_url"], data)
    files[k] = v

# ═══════════════════════════════════════════════════════════════════════════════
# Pentium PC open-source VGA/VBE option ROM (boot1.rom), hosted in this repo under
# bios/Pentium-PC/. Only the Matrox builds use it; the ET6000 build ignores it.
# boot0.rom (system BIOS) is not served because SeaBIOS is already built into the core.
# "overwrite": false makes the downloader leave an existing file alone, so a ROM
# the user supplied themselves is never replaced.
# ═══════════════════════════════════════════════════════════════════════════════
BIOS_SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bios", "Pentium-PC")
BIOS_URL_BASE = DB_URL.rsplit("/", 1)[0] + "/bios/Pentium-PC/"
with open(os.path.join(BIOS_SRC_DIR, "boot1.rom"), "rb") as f:
    data = f.read()
if len(data) != 65536:
    sys.exit(f"bios/Pentium-PC/boot1.rom: expected 65536 bytes, got {len(data)}")
k, v = entry("games/Pentium-PC/boot1.rom", BIOS_URL_BASE + "boot1.rom", data)
v["overwrite"] = False
files[k] = v

# ═══════════════════════════════════════════════════════════════════════════════
# Pentium PC AWE32 wave ROM (boot2.rom): linked from third-party mirrors, not hosted here.
# Only used by the Pentium-PC (AWE32) build. The file is pinned by SHA-1, so a
# changed or tampered upstream file is rejected instead of being published.
# "overwrite": false makes the downloader leave an existing boot2.rom alone, so a
# ROM the user supplied themselves is never replaced.
# ═══════════════════════════════════════════════════════════════════════════════
AWE32_PATH = "games/Pentium-PC/boot2.rom"
AWE32_SHA1 = "6ac3c1317c1acb83902397d7767763cca4de357a"
AWE32_SIZE = 1048576
AWE32_URLS = (
    "https://raw.githubusercontent.com/Abdess/retrobios/main/bios/IBM/PC/awe32.raw",
    "https://raw.githubusercontent.com/BaRRaKudaRain/PCem-ROMs/master/awe32.raw",
)
for url in AWE32_URLS:
    try:
        data = get(url)
    except Exception as e:
        print(f"  Warning: could not fetch {url}: {e}", file=sys.stderr)
        continue
    if len(data) == AWE32_SIZE and hashlib.sha1(data).hexdigest() == AWE32_SHA1:
        k, v = entry(AWE32_PATH, url, data)
        v["overwrite"] = False
        files[k] = v
        break
    print(f"  Warning: {url} does not match the pinned SHA-1, skipping", file=sys.stderr)
else:
    # Don't fail the whole daily run (and block every other core) over an optional ROM.
    # Keep the previous entry if there is one, so the file isn't removed from users' cards.
    try:
        prev = json.load(open("db.json"))["files"].get(AWE32_PATH)
    except (FileNotFoundError, KeyError):
        prev = None
    if prev:
        files[AWE32_PATH] = prev
        print("  Warning: AWE32 ROM unavailable, keeping previous db.json entry", file=sys.stderr)
    else:
        print("  Warning: AWE32 ROM unavailable and not in previous db.json, omitting", file=sys.stderr)

# ═══════════════════════════════════════════════════════════════════════════════
# ao486 TetriumDX 15 kHz variant (rtype-cpu): native 15 kHz output for arcade CRTs
# Only the RBF from releases/crt15k/ is tracked. The fork's other files duplicate
# the upstream Tetrium block above (boot ROMs, stable/oc builds), so they are skipped.
# The RBF is checked against the SHA256SUMS file published next to it.
# ═══════════════════════════════════════════════════════════════════════════════
CRT15K_REPO = "rtype-cpu/ao486_TetriumDX-crt15k"
listing = json.loads(get(f"https://api.github.com/repos/{CRT15K_REPO}/contents/releases/crt15k"))
sums = {}
for item in listing:
    if item["name"] == "SHA256SUMS":
        for line in get(item["download_url"]).decode().splitlines():
            parts = line.split()
            if len(parts) == 2:
                sums[parts[1].lstrip("*")] = parts[0]
crt15k_rbfs = [i for i in listing if i["name"].endswith(".rbf") and i.get("download_url")]
if not crt15k_rbfs:
    sys.exit("no TetriumDX crt15k rbf files found in releases/crt15k/")
for item in crt15k_rbfs:
    data = get(item["download_url"])
    want = sums.get(item["name"])
    if want and hashlib.sha256(data).hexdigest() != want:
        sys.exit(f"sha256 mismatch for {item['name']}")
    k, v = entry(f"{CORE_DIR}/{item['name']}", item["download_url"], data)
    files[k] = v

# ═══════════════════════════════════════════════════════════════════════════════
# z486 eXoDOS / eXoWin3x variants (flynnsbit): z486 with eXoDOS support
# RBFs are attached to GitHub releases. Some releases only hold screenshots, so use
# the newest release that has an RBF. Only the RBFs are tracked: boot0.rom would
# collide with the z486 one above, and the custom MiSTer_exo* binaries and
# exo_oss_tools.zip are not cores.
# ═══════════════════════════════════════════════════════════════════════════════
EXO_REPO = "flynnsbit/z486_MiSTer"
exo_releases = json.loads(get(f"https://api.github.com/repos/{EXO_REPO}/releases"))
exo_rel = next((r for r in exo_releases
                if not r.get("draft") and any(a["name"].endswith(".rbf") for a in r["assets"])), None)
if not exo_rel:
    sys.exit("no flynnsbit z486 release with rbf assets found")
for a in exo_rel["assets"]:
    if not a["name"].endswith(".rbf"):
        continue
    data = get(a["browser_download_url"])
    if a.get("digest", "").startswith("sha256:") and \
            hashlib.sha256(data).hexdigest() != a["digest"][7:]:
        sys.exit(f"sha256 mismatch for {a['name']}")
    k, v = entry(f"{CORE_DIR}/{a['name']}", a["browser_download_url"], data)
    files[k] = v

# ═══════════════════════════════════════════════════════════════════════════════
# Keep only the latest dated RBF per core prefix, then write db.json
# ═══════════════════════════════════════════════════════════════════════════════
print("Deduplicating RBFs:")
files = keep_latest_rbfs(files)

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
print("\nFiles in db.json:")
print("\n".join(f"  {p}" for p in sorted(files)))
