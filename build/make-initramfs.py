#!/usr/bin/env python3
"""Build a tiny BusyBox initramfs (newc cpio, gzip) for the mini kernel.

Written in pure Python so device nodes (/dev/console etc.) can be put in
the archive without root, fakeroot, or cpio.
"""
import argparse
import gzip
import os
import shutil
import stat
import subprocess
import sys

INIT = """#!/bin/sh
export PATH=/bin:/sbin
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mount -t tmpfs tmpfs /tmp
hostname custom-mini
echo
echo "==============================================="
echo "  custom-mini-linux: initramfs is running"
echo "==============================================="
uname -a
echo "cmdline: $(cat /proc/cmdline)"
echo "memory:"
grep -E 'MemTotal|MemFree' /proc/meminfo
echo "filesystems:"
cat /proc/filesystems
echo "BOOT_TEST_OK"
sync
poweroff -f
# If poweroff returns, do not exit init (that would panic the kernel).
while true; do sleep 3600; done
"""

FALLBACK_APPLETS = [
    "sh", "mount", "umount", "echo", "cat", "ls", "grep", "hostname",
    "uname", "sync", "poweroff", "reboot", "sleep", "mkdir", "mknod",
    "dmesg", "ps", "free", "df", "vi", "clear", "env", "id", "pwd",
]


def applets(busybox):
    try:
        out = subprocess.run(
            [busybox, "--list"], capture_output=True, text=True, timeout=10
        )
        names = [n.strip() for n in out.stdout.splitlines() if n.strip()]
        if names:
            return names
    except Exception:
        pass
    return FALLBACK_APPLETS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output")
    ap.add_argument("--busybox", default=shutil.which("busybox"))
    args = ap.parse_args()
    if not args.busybox or not os.path.isfile(args.busybox):
        sys.exit("busybox binary not found; pass --busybox PATH")
    with open(args.busybox, "rb") as fh:
        busybox_data = fh.read()

    # (name, mode, data, rdev_major, rdev_minor)
    entries = []
    for d in [".", "bin", "sbin", "proc", "sys", "dev", "tmp", "etc", "mnt", "root"]:
        entries.append((d, stat.S_IFDIR | 0o755, b"", 0, 0))
    entries.append(("bin/busybox", stat.S_IFREG | 0o755, busybox_data, 0, 0))
    for name in applets(args.busybox):
        if name == "busybox" or "/" in name:
            continue
        entries.append((f"bin/{name}", stat.S_IFLNK | 0o777, b"busybox", 0, 0))
    entries.append(("init", stat.S_IFREG | 0o755, INIT.encode(), 0, 0))
    entries.append(("etc/passwd", stat.S_IFREG | 0o644,
                    b"root:x:0:0:root:/root:/bin/sh\n", 0, 0))
    entries.append(("etc/group", stat.S_IFREG | 0o644, b"root:x:0:\n", 0, 0))
    # Device nodes the kernel/init need before devtmpfs is mounted.
    entries.append(("dev/console", stat.S_IFCHR | 0o600, b"", 5, 1))
    entries.append(("dev/null", stat.S_IFCHR | 0o666, b"", 1, 3))
    entries.append(("dev/tty", stat.S_IFCHR | 0o666, b"", 5, 0))
    entries.append(("dev/ttyS0", stat.S_IFCHR | 0o600, b"", 4, 64))

    out = bytearray()
    for ino, (name, mode, data, rmaj, rmin) in enumerate(entries, start=1):
        name_b = name.encode() + b"\0"
        fields = [
            ino, mode, 0, 0, 1, 0, len(data), 0, 0, rmaj, rmin, len(name_b), 0,
        ]
        header = b"070701" + b"".join(b"%08x" % f for f in fields)
        out += header + name_b
        out += b"\0" * (-len(out) % 4)
        out += data
        out += b"\0" * (-len(out) % 4)
    # Trailer
    name_b = b"TRAILER!!!\0"
    fields = [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, len(name_b), 0]
    out += b"070701" + b"".join(b"%08x" % f for f in fields) + name_b
    out += b"\0" * (-len(out) % 4)

    with open(args.output, "wb") as fh:
        fh.write(gzip.compress(bytes(out), compresslevel=9, mtime=0))
    print(f"wrote {args.output}: {os.path.getsize(args.output)} bytes, "
          f"{len(entries)} entries, busybox {len(busybox_data)} bytes")


if __name__ == "__main__":
    main()
