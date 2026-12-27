#!/usr/bin/env python3
"""Inject modular touch driver into the libra initrd and insmod in order.

firmware_class.ko must be loaded before atmel_mxt_ts.ko (which needs
request_firmware*). Keeps CONFIG_FW_LOADER=m so rootfs firmware_class.ko
never collides with a built-in symbol. Failure to load never blocks boot.

Works directly on the newc cpio byte stream (no extract/repack on disk), so
it never calls mknod for device nodes like dev/console and needs no root.
"""
import argparse
import gzip
from pathlib import Path

FIELDS = (
    "ino", "mode", "uid", "gid", "nlink", "mtime", "filesize",
    "devmajor", "devminor", "rdevmajor", "rdevminor", "namesize", "check",
)
MAGIC = "070701"


def align4(n):
    return (n + 3) & ~3


def parse_newc(data):
    """Return list of (header dict, name bytes, payload bytes)."""
    entries = []
    pos = 0
    while pos + 110 <= len(data):
        hdr = data[pos:pos + 110]
        if hdr[:6].decode("ascii", "replace") != MAGIC:
            break
        vals = {}
        off = 6
        for f in FIELDS:
            vals[f] = int(hdr[off:off + 8], 16)
            off += 8
        pos += 110
        namesize = vals["namesize"]
        name = data[pos:pos + namesize]
        pos = align4(pos + namesize)
        filesize = vals["filesize"]
        payload = data[pos:pos + filesize]
        pos = align4(pos + filesize)
        entries.append((vals, name, payload))
        if name.rstrip(b"\0") == b"TRAILER!!!":
            break
    return entries


def emit_newc(entries):
    out = bytearray()
    for vals, name, payload in entries:
        vals = dict(vals)
        vals["namesize"] = len(name) + 1
        vals["filesize"] = len(payload)
        line = MAGIC + "".join(f"{vals[f]:08x}" for f in FIELDS)
        out += line.encode("ascii")
        out += name + b"\0"
        out += b"\0" * (align4(len(out)) - len(out))
        out += payload
        out += b"\0" * (align4(len(out)) - len(out))
    out += b"\0" * (512 - (len(out) % 512))
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--initrd", type=Path, required=True)
    ap.add_argument("--ko", type=Path, action="append", required=True,
                    help="module to add; repeat in load order")
    args = ap.parse_args()

    rd_gz = args.initrd.read_bytes()
    assert rd_gz[:2] == b"\x1f\x8b", "initrd must be gzip"
    raw = gzip.decompress(rd_gz)
    entries = parse_newc(raw)
    assert any(n.rstrip(b"\0") == b"TRAILER!!!" for _, n, _ in entries), \
        "missing cpio TRAILER!!!"

    names = []
    for ko in args.ko:
        data = ko.read_bytes()
        assert data[:4] == b"\x7fELF", f"{ko} must be an ELF object"
        names.append((ko.name, data))

    # Edit /init in place.
    anchor = b"mount -t tmpfs tmpfs /run\n"
    found = 0
    for i, (vals, name, payload) in enumerate(entries):
        if name.rstrip(b"\0") == b"init":
            assert payload.count(anchor) == 1, f"anchor count={payload.count(anchor)}"
            lines = [b"# Load modular Atmel mXT336t touch driver (CONFIG_FW_LOADER=m)."]
            for nm, _ in names:
                lines.append(
                    f"insmod /lib/modules/{nm} >> /run/atmel-mod.log 2>&1 || true".encode()
                )
            inject = b"\n".join(lines) + b"\n"
            entries[i] = (vals, name, payload.replace(anchor, anchor + inject))
            found += 1
    assert found == 1, f"init entry count={found}"

    # Append modules before TRAILER!!! (regular file mode 0100644).
    trailer_idx = next(
        i for i, (_, n, _) in enumerate(entries) if n.rstrip(b"\0") == b"TRAILER!!!"
    )
    for nm, data in names:
        hd = {f: 0 for f in FIELDS}
        hd.update(mode=0o100644, nlink=1)
        entries.insert(trailer_idx, (hd, f"lib/modules/{nm}".encode(), data))
        trailer_idx += 1
    tv, tn, tp = entries[trailer_idx]
    entries[trailer_idx] = ({f: 0 for f in FIELDS}, tn, b"")

    out = gzip.compress(emit_newc(entries), compresslevel=6, mtime=0)
    args.initrd.write_bytes(out)
    print("initrd", len(out), "files", len(entries) - 1)
    for nm, data in names:
        print("  +", nm, len(data))


if __name__ == "__main__":
    main()
