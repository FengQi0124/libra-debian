#!/usr/bin/env python3
"""Rebuild a libra boot.img by swapping only kernel + DTB, then prepend lk2nd.

Reuses the exact ramdisk, cmdline, board name and QCDT PMIC entries of a known
good base boot image so rootfs/userdata are never touched.
"""
import argparse
import hashlib
import struct
import zipfile
import stat
from pathlib import Path


def align(value, page):
    return (value + page - 1) // page * page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, required=True)
    ap.add_argument("--kernel", type=Path, required=True)
    ap.add_argument("--dtb", type=Path, required=True)
    ap.add_argument("--lk2nd", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--zip", type=Path, required=True)
    args = ap.parse_args()

    base = args.base.read_bytes()
    assert base[:8] == b"ANDROID!"
    f = list(struct.unpack_from("<10I", base, 8))
    page = f[7]
    assert page in (2048, 4096, 8192, 16384)

    koff = page
    roff = koff + align(f[0], page)
    dt_start = roff + align(f[2], page)
    kernel = args.kernel.read_bytes()
    ramdisk = base[roff:roff + f[2]]
    assert kernel[56:60] == b"ARM\x64", "kernel must be uncompressed ARM64 Image"
    assert ramdisk[:2] == b"\x1f\x8b", "ramdisk must be gzip"

    dt_magic, version, count = struct.unpack_from("<4sII", base, dt_start)
    assert dt_magic == b"QCDT" and version == 3
    entries = [struct.unpack_from("<10I", base, dt_start + 12 + i * 40)[:8]
               for i in range(count)]

    dtb = args.dtb.read_bytes()
    assert dtb[:4] == b"\xd0\x0d\xfe\xed"
    assert struct.unpack_from(">I", dtb, 4)[0] == len(dtb)
    dt_offset = align(12 + len(entries) * 40, page)
    dt_size = align(len(dtb), page)
    table = bytearray(struct.pack("<4sII", b"QCDT", 3, len(entries)))
    for entry in entries:
        table.extend(struct.pack("<10I", *entry, dt_offset, dt_size))
    table.extend(bytes(dt_offset - len(table)))
    table.extend(dtb)
    table.extend(bytes(dt_size - len(dtb)))

    f[0], f[2], f[8] = len(kernel), len(ramdisk), len(table)
    digest = hashlib.sha1()
    for payload in (kernel, ramdisk, b"", table):
        digest.update(payload)
        digest.update(struct.pack("<I", len(payload)))
    header = bytearray(b"ANDROID!" + struct.pack("<10I", *f))
    header.extend(base[48:64])
    header.extend(base[64:64 + 512])
    header.extend(digest.digest().ljust(32, b"\0"))
    header.extend(bytes(page - len(header)))
    boot = bytearray(header)
    for payload in (kernel, ramdisk, table):
        boot.extend(payload)
        boot.extend(bytes(align(len(payload), page) - len(payload)))

    lk2nd = args.lk2nd.read_bytes()
    OFFSET = 512 * 1024
    assert len(lk2nd) <= OFFSET
    combined = lk2nd + bytes(OFFSET - len(lk2nd)) + bytes(boot)
    args.output.write_bytes(combined)
    for off, tag in ((0, "lk2nd"), (OFFSET, "debian")):
        h = struct.unpack_from("<10I", combined, off + 8)
        assert combined[off:off + 8] == b"ANDROID!", tag
        print(tag, "kernel", h[0], "ramdisk", h[2], "dt", h[8], "page", h[7])
    print("combined", len(combined), hashlib.sha256(combined).hexdigest())

    ub = '''#!/sbin/sh
OUTFD=/proc/self/fd/$2
ui_print() { echo "ui_print $1" >> "$OUTFD"; echo "ui_print" >> "$OUTFD"; }
ui_print "=== libra Debian: lk2nd + Atmel touch boot ==="
ui_print "- Flashing boot only (lk2nd @0 + kernel/DTB @512K)."
ui_print "- userdata / Debian rootfs / WiFi / VNC config untouched."
unzip -p "$3" boot.img > /dev/block/bootdevice/by-name/boot || { ui_print "ERROR: boot flash failed"; exit 1; }
sync
ui_print "- Done. Reboot to Debian."
'''
    with zipfile.ZipFile(args.zip, "w", compression=zipfile.ZIP_STORED) as z:
        zi = zipfile.ZipInfo("META-INF/com/google/android/update-binary")
        zi.external_attr = (stat.S_IFREG | 0o755) << 16
        zi.compress_type = zipfile.ZIP_STORED
        z.writestr(zi, ub)
        zi2 = zipfile.ZipInfo("boot.img")
        zi2.external_attr = (stat.S_IFREG | 0o644) << 16
        zi2.compress_type = zipfile.ZIP_STORED
        z.writestr(zi2, combined)
    print("zip", args.zip.stat().st_size, hashlib.sha256(args.zip.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
