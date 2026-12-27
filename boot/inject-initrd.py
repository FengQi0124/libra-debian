#!/usr/bin/env python3
"""Inject modular touch driver into the libra initrd and insmod in order.

firmware_class.ko must be loaded before atmel_mxt_ts.ko (which needs
request_firmware*). Keeps CONFIG_FW_LOADER=m so rootfs firmware_class.ko
never collides with a built-in symbol. Failure to load never blocks boot.
"""
import argparse
import gzip
import subprocess
import tempfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--initrd", type=Path, required=True)
    ap.add_argument("--ko", type=Path, action="append", required=True,
                    help="module to add; repeat in load order")
    args = ap.parse_args()

    rd_gz = args.initrd.read_bytes()
    assert rd_gz[:2] == b"\x1f\x8b", "initrd must be gzip"

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "root"
        root.mkdir()
        subprocess.run(
            ["sh", "-c", "gzip -dc | cpio -idm --quiet"],
            input=rd_gz, cwd=root, check=True,
        )
        moddir = root / "lib" / "modules"
        moddir.mkdir(parents=True, exist_ok=True)

        names = []
        for ko in args.ko:
            data = ko.read_bytes()
            assert data[:4] == b"\x7fELF", f"{ko} must be an ELF object"
            (moddir / ko.name).write_bytes(data)
            names.append(ko.name)

        init = root / "init"
        s = init.read_text()
        anchor = "mount -t tmpfs tmpfs /run\n"
        assert s.count(anchor) == 1, f"anchor count={s.count(anchor)}"
        lines = ["# Load modular Atmel mXT336t touch driver (CONFIG_FW_LOADER=m)."]
        for name in names:
            lines.append(f"insmod /lib/modules/{name} >> /run/atmel-mod.log 2>&1 || true")
        init.write_text(s.replace(anchor, anchor + "\n".join(lines) + "\n"))
        init.chmod(0o755)

        files = sorted(str(p.relative_to(root)) for p in root.rglob("*"))
        proc = subprocess.run(
            ["cpio", "-o", "--format=newc", "--quiet"],
            cwd=root, input=("\n".join(files) + "\n").encode(),
            capture_output=True, check=True,
        )
        args.initrd.write_bytes(gzip.compress(proc.stdout, compresslevel=6, mtime=0))
        print("initrd", args.initrd.stat().st_size, "files", len(files))
        for name in names:
            print("  +", name, (moddir / name).stat().st_size)


if __name__ == "__main__":
    main()
