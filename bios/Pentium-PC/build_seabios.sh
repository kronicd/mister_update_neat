#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 bender
#
# Clones and builds open-source SeaBIOS (64 KB system BIOS 0xF0000..0xFFFFF
# zero-padded to 256 KB -> fw/roms/boot0.rom, and 64 KB standard VGA/VBE Option
# ROM -> fw/roms/boot1.rom) for Socket 7 Intel 430TX/440FX + PIIX4 hardware.
# Generated ROMs are untracked in git.

set -euo pipefail

FW_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="${FW_DIR}/seabios-src"
ROM_DIR="${FW_DIR}/roms"
SEABIOS_REPO="${SEABIOS_REPO:-https://git.seabios.org/seabios.git}"
SEABIOS_REF="${SEABIOS_REF:-rel-1.16.3}"

mkdir -p "$ROM_DIR"

if [[ ! -d "$SRC_DIR/.git" ]]; then
    git clone --depth 1 --branch "$SEABIOS_REF" "$SEABIOS_REPO" "$SRC_DIR"
fi

cat > "${SRC_DIR}/.config" <<'EOF'
CONFIG_ROM_SIZE=64
# CONFIG_XEN is not set
# CONFIG_THREADS is not set
# CONFIG_BOOTSPLASH is not set
# CONFIG_BOOTORDER is not set
# CONFIG_FW_ROMFILE_LOAD is not set
# CONFIG_ACPI is not set
# CONFIG_ACPI_DSDT is not set
# CONFIG_ACPI_PARSE is not set
# CONFIG_MPTABLE is not set
# CONFIG_USE_SMM is not set
# CONFIG_CALL32_SMM is not set
# CONFIG_S3_RESUME is not set
# CONFIG_FLASH_FLOPPY is not set
# CONFIG_SERCON is not set
# CONFIG_VGAHOOKS is not set
# CONFIG_MTRR_INIT is not set
# CONFIG_MALLOC_UPPERMEMORY is not set
# CONFIG_USB is not set
# CONFIG_TCGBIOS is not set
# CONFIG_MPT_SCSI is not set
# CONFIG_LSI_SCSI is not set
# CONFIG_ESP_SCSI is not set
# CONFIG_MEGASAS is not set
# CONFIG_PVSCSI is not set
# CONFIG_NVME is not set
# CONFIG_SDCARD is not set
# CONFIG_VIRTIO_BLK is not set
# CONFIG_VIRTIO_SCSI is not set
# CONFIG_AHCI is not set
# CONFIG_DEBUG_IO is not set
CONFIG_ATA=y
CONFIG_ATA_DMA=y
CONFIG_ATA_PIO32=y
CONFIG_CDROM_BOOT=y
CONFIG_CDROM_EMU=y
CONFIG_FLOPPY=y
CONFIG_PS2PORT=y
CONFIG_KEYBOARD=y
CONFIG_KBD_CALL_INT15_4F=y
CONFIG_MOUSE=y
CONFIG_SERIAL=y
CONFIG_LPT=y
CONFIG_RTC_TIMER=y
CONFIG_TSC_TIMER=y
CONFIG_PMTIMER=y
CONFIG_BOOT=y
CONFIG_BOOTMENU=y
CONFIG_PCIBIOS=y
CONFIG_APMBIOS=y
CONFIG_PNPBIOS=y
CONFIG_OPTIONROMS=y
CONFIG_PMM=y
CONFIG_PIRTABLE=y
# CONFIG_SMBIOS is not set
# CONFIG_HOST_BIOS_GEOMETRY is not set
CONFIG_DEBUG_LEVEL=0
CONFIG_BUILD_VGABIOS=y
CONFIG_VGA_STANDARD_VGA=y
CONFIG_VGA_PCI=y
CONFIG_OVERRIDE_PCI_ID=y
CONFIG_VGA_VID=0x102b
CONFIG_VGA_DID=0x0519
CONFIG_VGA_VBE=y
EOF

# Patch SeaBIOS for Socket 7 hardware:
#   1. ATA BM-DMA falls back to PIO when invoked in Virtual-8086 / protected mode
#      (CR0.PE == 1 via unprivileged SMSW), where ES:BX is a paged V86 linear
#      address rather than a physical PRDT address.
#   2. Recognize Intel 82439TX (0x7100) alongside Intel 82441FX (0x1237) for PAM
#      BIOS shadow unlock/lock and PIIX PCI IRQ routing.
#   3. Honor VERSION override in scripts/buildversion.py so builds are reproducible
#      and never embed hostnames.
python3 - "${SRC_DIR}" <<'PY'
import pathlib
import sys

src = pathlib.Path(sys.argv[1])

ata_p = src / "src" / "hw" / "ata.c"
ata_txt = ata_p.read_text()
if "cr0_vm86_read() & CR0_PE" not in ata_txt:
    needle = "    if (! CONFIG_ATA_DMA)\n        return -1;\n"
    patch = (
        needle
        + "    if (cr0_vm86_read() & CR0_PE)\n"
        + "        // Virtual-8086 callers pass paged linear addresses; use PIO.\n"
        + "        return -1;\n"
    )
    if needle not in ata_txt:
        raise SystemExit("ERROR: ata_try_dma anchor not found in src/hw/ata.c")
    ata_p.write_text(ata_txt.replace(needle, patch, 1))

sh_p = src / "src" / "fw" / "shadow.c"
sh_txt = sh_p.read_text()
if "PCI_DEVICE_ID_INTEL_82439TX" not in sh_txt:
    n1 = "        if (vendor == PCI_VENDOR_ID_INTEL\n            && device == PCI_DEVICE_ID_INTEL_82441) {"
    p1 = "        if (vendor == PCI_VENDOR_ID_INTEL\n            && (device == PCI_DEVICE_ID_INTEL_82441 || device == PCI_DEVICE_ID_INTEL_82439TX)) {"
    n2 = "    if (device == PCI_DEVICE_ID_INTEL_82441)\n        make_bios_readonly_intel(ShadowBDF, I440FX_PAM0);"
    p2 = "    if (device == PCI_DEVICE_ID_INTEL_82441 || device == PCI_DEVICE_ID_INTEL_82439TX)\n        make_bios_readonly_intel(ShadowBDF, I440FX_PAM0);"
    if n1 not in sh_txt or n2 not in sh_txt:
        raise SystemExit("ERROR: 82441 PAM anchor not found in src/fw/shadow.c")
    sh_p.write_text(sh_txt.replace(n1, p1, 1).replace(n2, p2, 1))

pci_p = src / "src" / "fw" / "pciinit.c"
pci_txt = pci_p.read_text()
if "PCI_DEVICE_ID_INTEL_82439TX" not in pci_txt:
    n1 = "    PCI_DEVICE(PCI_VENDOR_ID_INTEL, PCI_DEVICE_ID_INTEL_82441,\n               i440fx_mem_addr_setup),"
    p1 = (
        n1
        + "\n    PCI_DEVICE(PCI_VENDOR_ID_INTEL, PCI_DEVICE_ID_INTEL_82439TX,\n"
        + "               i440fx_mem_addr_setup),"
    )
    if n1 not in pci_txt:
        raise SystemExit("ERROR: pci_platform_tbl anchor not found in src/fw/pciinit.c")
    pci_p.write_text(pci_txt.replace(n1, p1, 1))

bv_p = src / "scripts" / "buildversion.py"
bv_txt = bv_p.read_text()
if 'os.environ.get("VERSION")' not in bv_txt:
    needle = "    cleanbuild, toolstr = tool_versions(options.tools)\n"
    patch = (
        needle
        + '    env_ver = os.environ.get("VERSION")\n'
        + "    if env_ver:\n"
        + "        write_version(outfile, env_ver, toolstr)\n"
        + "        return\n"
    )
    if needle not in bv_txt:
        raise SystemExit("ERROR: tool_versions anchor not found in scripts/buildversion.py")
    bv_p.write_text(bv_txt.replace(needle, patch, 1))
PY

rm -f "${SRC_DIR}/out/autoversion.h" "${SRC_DIR}/out/autovgaversion.h" \
      "${SRC_DIR}/out/version.o" "${SRC_DIR}/out/vgaversion.o" \
      "${SRC_DIR}/out/romlayout16.lds"

SEABIOS_CLEAN_VER="rel-1.16.3-0-ga6ed6b7-1997-Socket7"
make -C "$SRC_DIR" PYTHON=python3 olddefconfig
VERSION="$SEABIOS_CLEAN_VER" make -C "$SRC_DIR" -j"$(nproc)" PYTHON=python3 \
    VERSION="$SEABIOS_CLEAN_VER" EXTRAVERSION="-1997-Socket7" \
    out/bios.bin out/vgabios.bin

# Prepend 192 KB of 0x00 (0x00000..0x2FFFF) to 64 KB bios.bin -> 256 KB boot0.rom,
# and pad boot1.rom to 64 KB if smaller.
python3 - "${SRC_DIR}/out/bios.bin" "${ROM_DIR}/boot0.rom" \
          "${SRC_DIR}/out/vgabios.bin" "${ROM_DIR}/boot1.rom" <<'PY'
import sys

bios_in, boot0_out, vga_in, boot1_out = sys.argv[1:5]

b0 = open(bios_in, "rb").read()
if len(b0) != 65536:
    raise SystemExit(f"ERROR: expected 64 KB out/bios.bin, got {len(b0)} bytes")
boot0 = (b"\x00" * 196608) + b0
assert len(boot0) == 262144 and boot0[:196608] == b"\x00" * 196608
open(boot0_out, "wb").write(boot0)

b1 = open(vga_in, "rb").read()
if len(b1) < 65536:
    b1 = b1 + b"\xff" * (65536 - len(b1))
open(boot1_out, "wb").write(b1)
PY

ls -lh "${ROM_DIR}/boot0.rom" "${ROM_DIR}/boot1.rom"
