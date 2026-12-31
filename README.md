# MiSTer custom cores database

Downloader database for custom and third-party MiSTer cores not in the main distribution. A GitHub Actions workflow rebuilds `db.json` daily and keeps only the latest dated RBF per core — older versions are automatically removed by the MiSTer downloader on the next `update_all` run.

## Cores tracked

### z486 (nand2mario)
- **Source:** [nand2mario/z486_MiSTer](https://github.com/nand2mario/z486_MiSTer) latest release
- **Files:** `z486_*.rbf` + `boot0.rom`, `boot1.rom`
- **Destination:** `_Unstable/_custom/`, `games/Z486/`

### z486 overclocked variants (P2i Lab)
- **Source:** https://p2i-lab.com/486/
- **Files:** `z486dx2p_*.rbf`, `z486fast*_*.rbf`
- **Destination:** `_Unstable/_custom/`

### ao486 TetriumDX/SX (ZbuntowanyKamulec)
- **Source:** [ZbuntowanyKamulec/ao486_TetriumDX_MiSTer](https://github.com/ZbuntowanyKamulec/ao486_TetriumDX_MiSTer) `releases/`
- **Files:** `ao486_TetriumDX_*.rbf`, `ao486_TetriumSX_*.rbf` (stable + OC), boot ROMs, Windows drivers
- **Destination:** `_Unstable/_custom/`, `games/AO486/`, `games/AO486/drv/`

### ao486 TetriumDX 15 kHz (rtype-cpu)
- **Source:** [rtype-cpu/ao486_TetriumDX-crt15k](https://github.com/rtype-cpu/ao486_TetriumDX-crt15k) `releases/crt15k/`
- **Files:** `ao486_tdx15k_*.rbf`
- **Destination:** `_Unstable/_custom/`
- **Notes:** Native 15 kHz output for arcade CRTs. It uses the boot ROMs from the Tetrium entry above. The core can hang with a `boot0.rom` older than 2026-11-20.

### z486 eXoDOS / eXoWin3x (flynnsbit)
- **Source:** [flynnsbit/z486_MiSTer](https://github.com/flynnsbit/z486_MiSTer) latest release with an RBF
- **Files:** `eXoDOS_*.rbf`, `eXoWin3x_*.rbf`
- **Destination:** `_Unstable/_custom/`
- **Notes:** Only the cores are tracked. The release also ships custom `MiSTer_exo*` main binaries and `exo_oss_tools.zip`, which you install yourself.

### Pentium PC (MiSTer-devel)
- **Source:** [MiSTer-devel/Pentium-PC_MiSTer](https://github.com/MiSTer-devel/Pentium-PC_MiSTer) `releases/`
- **Files:** `Pentium-PC_*.rbf`
- **Destination:** `_Unstable/_custom/`
- **Notes:** The ET6000 build needs no boot ROMs, since SeaBIOS is built into the core. The Matrox builds need a `boot1.rom`, so the downloader installs an open-source one from [`bios/Pentium-PC/`](bios/Pentium-PC/) to `games/Pentium-PC/`. An existing `boot1.rom` is never overwritten. Put disk images in `games/Pentium-PC/`.

## Setup

Add to `downloader.ini` on your MiSTer:

```ini
[x86_in_dev]
db_url = https://raw.githubusercontent.com/kronicd/mister_update_neat/main/db.json
```

Then run `update_all` or the downloader script. Cores appear in `_Unstable/_custom/`.

## Contributing

To add a core, see [CONTRIBUTING.md](CONTRIBUTING.md).

## How it works

`scripts/build_db.py` fetches the latest releases from each source, hashes them, and generates `db.json`. The `keep_latest_rbfs()` function ensures only the newest dated RBF per core prefix is listed — when a new version appears, the old one drops from `db.json` and the downloader removes it.

The GitHub Actions workflow runs daily at 05:17 UTC. If nothing changed, no commit is made (a weekly keepalive commit on Mondays prevents GitHub from disabling the schedule).
