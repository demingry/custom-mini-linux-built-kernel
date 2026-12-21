#!/usr/bin/env bash
# Configure a real, bootable-but-mini x86_64 Linux kernel:
# start from tinyconfig, then turn back on only what a small
# QEMU / initramfs system needs. Everything is built-in (no modules).
set -euo pipefail

src="${1:?usage: configure.sh <kernel-source-dir>}"
cd "$src"

make tinyconfig

cfg() { scripts/config "$@"; }

# Identity
cfg --set-str LOCALVERSION "-custom-mini"
cfg --disable LOCALVERSION_AUTO

# Core / console
cfg --enable PRINTK
cfg --enable TTY
cfg --enable SERIAL_8250
cfg --enable SERIAL_8250_CONSOLE
cfg --enable MULTIUSER
cfg --enable BINFMT_ELF
cfg --enable BINFMT_SCRIPT
cfg --enable IKCONFIG
cfg --enable IKCONFIG_PROC

# Initramfs + filesystems
cfg --enable BLK_DEV_INITRD
cfg --enable RD_GZIP
cfg --enable RD_XZ
cfg --enable RD_ZSTD
cfg --enable DEVTMPFS
cfg --enable DEVTMPFS_MOUNT
cfg --enable SHMEM
cfg --enable TMPFS
cfg --enable PROC_FS
cfg --enable SYSFS
cfg --enable EXT4_FS
cfg --enable VFAT_FS
cfg --enable NLS_CODEPAGE_437
cfg --enable NLS_ISO8859_1
cfg --enable OVERLAY_FS

# Platform: PCI / ACPI / SMP / virtio (QEMU)
cfg --enable PCI
cfg --enable ACPI
cfg --enable SMP
cfg --enable BLOCK
cfg --enable VIRTIO_MENU
cfg --enable NETDEVICES
cfg --enable VIRTIO
cfg --enable VIRTIO_PCI
cfg --enable VIRTIO_BLK
cfg --enable VIRTIO_NET
cfg --enable SCSI
cfg --enable BLK_DEV_SD
cfg --enable ATA
cfg --enable SATA_AHCI

# Networking (basic IPv4)
cfg --enable NET
cfg --enable PACKET
cfg --enable UNIX
cfg --enable INET
cfg --enable IPV6

# Containers-ish basics
cfg --enable CGROUPS
cfg --enable NAMESPACES
cfg --enable SECCOMP

# Compression + no modules: one self-contained bzImage
cfg --enable KERNEL_XZ
cfg --disable MODULES
cfg --disable DEBUG_INFO
cfg --disable DEBUG_KERNEL

make olddefconfig

# Fail loudly if a core option was silently dropped by dependencies.
missing=0
for opt in PRINTK TTY SERIAL_8250_CONSOLE BLK_DEV_INITRD DEVTMPFS \
           TMPFS PROC_FS SYSFS BINFMT_ELF EXT4_FS VIRTIO_BLK; do
  if ! grep -q "^CONFIG_${opt}=y" .config; then
    echo "ERROR: CONFIG_${opt} is not enabled" >&2
    missing=1
  fi
done
[ "$missing" -eq 0 ]

echo "Enabled options: $(grep -c '=y' .config)"
grep -E '^CONFIG_(LOCALVERSION|SERIAL_8250_CONSOLE|VIRTIO_BLK|EXT4_FS)=' .config
