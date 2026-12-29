# Pentium-PC boot ROMs (open-source SeaBIOS)

Open-source `boot0.rom` and `boot1.rom` for the [Pentium-PC_MiSTer](https://github.com/MiSTer-devel/Pentium-PC_MiSTer) core, built from SeaBIOS. No retail BIOS images are in this directory.

The downloader installs `boot1.rom` to `/media/fat/games/Pentium-PC/` and does not replace a file that is already there. `boot0.rom` is not installed by the downloader, because SeaBIOS is already built into the core. Copy it there by hand if you want it.

| File | Size | SHA-256 | Needed by |
|------|------|---------|-----------|
| `boot0.rom` | 256 KB | `160cac9e15af9febc45609347b882d7704c5a57f4f8b8c3cee2abf755ef8b6fc` | Nothing. It is optional. |
| `boot1.rom` | 64 KB | `e377409fef666cc71c6625fc4d8d54288ea5c9fc2d462088a02053ac9caac639` | The Matrox builds (`Pentium-PC`, `Pentium-PC_GUS`). The ET6000 build ignores it. |

**`boot0.rom`** is the system BIOS. `Pentium-PC_ET6000` already contains a built-in SeaBIOS, so you only need this file to override it. The file is the 64 KB SeaBIOS image preceded by 192 KB of zeros, which is the layout the core loads.

**`boot1.rom`** is a standard VGA/VBE option ROM, with PCI vendor `102B` and device `0519` (Matrox Millennium MGA-2064W) in its header.

These files have not been tested on hardware by the maintainers of this repo.

## How they were built

`build_seabios.sh` here is the upstream script from `MiSTer-devel/Pentium-PC_MiSTer` (`fw/build_seabios.sh`, identical at commit `8b80a430f71fb31c414a64fdb534cd031aea4d8d` to the version first built from `bender65816/Pentium-PC_MiSTer` commit `b660beeb22b3d6f1ec0f93e4eddd26ad8484bd64`) with one added line, `CONFIG_OVERRIDE_PCI_ID=y`. Without it SeaBIOS ignores the Matrox vendor and device IDs and writes `0000:0000` into `boot1.rom`.

The script clones SeaBIOS `rel-1.16.3` from `https://git.seabios.org/seabios.git`, applies the patches listed in the script, and builds it. The build ran in a Debian 12 container with `git make gcc binutils python3`:

```sh
cd bios/Pentium-PC
./build_seabios.sh        # writes roms/boot0.rom and roms/boot1.rom
```

On macOS the script doesn't run directly (it needs GNU binutils and `nproc`), so use a Linux container. The output may not be byte-for-byte reproducible on other toolchain versions, so compare against the hashes above for the same environment only.

## Licenses

- SeaBIOS is licensed under LGPL-3.0 (`COPYING.LESSER.seabios`). The ROMs contain SeaBIOS code. The corresponding source is the upstream SeaBIOS tag `rel-1.16.3` plus the patches embedded in `build_seabios.sh`.
- `build_seabios.sh` is Copyright (c) 2026 bender, GPL-3.0-or-later (`LICENSE.build-script`).
