# custom-mini-linux-built-kernel

A real Linux kernel, compiled by GitHub Actions into a small,
self-contained x86_64 `bzImage`.

- **Kernel:** Linux 7.3.10, downloaded from
  [kernel.org](https://www.kernel.org/) and verified against its
  published SHA-256 sums in the workflow.
- **Config:** `tinyconfig` plus the explicit options in
  [`build/configure.sh`](build/configure.sh) — serial console,
  initramfs (gzip/xz/zstd), devtmpfs, tmpfs, proc/sysfs, ext4, VFAT,
  overlayfs, PCI/ACPI/SMP, virtio block + net, basic IPv4/IPv6.
  No loadable modules: everything is built in.
- **Local version:** `-custom-mini`, so `uname -r` reports
  `7.3.10-custom-mini`.

## Output

After a successful run, the workflow commits the result into
[`dist/`](dist/) and also uploads it as a workflow artifact:

| File | What it is |
| --- | --- |
| `dist/bzImage` | The built kernel image |
| `dist/config-7.3.10-custom-mini-x86_64` | The exact `.config` used |
| `dist/BUILD-INFO.txt` | Version, source, run id, size |
| `dist/SHA256SUMS` | SHA-256 of the files above |

## Build it again

Actions tab → **Build custom mini Linux kernel** → *Run workflow*.
Pushing a change to the workflow or `build/` on `main` also builds.
To build a different kernel, change `KERNEL_VERSION` in
[`.github/workflows/build-kernel.yml`](.github/workflows/build-kernel.yml).

## Try it in QEMU

The kernel needs an initramfs (or a root filesystem) to boot into
userspace:

```sh
qemu-system-x86_64 \
  -kernel dist/bzImage \
  -initrd initramfs.cpio.gz \
  -append "console=ttyS0" \
  -nographic
```

Linux is GPL-2.0; see kernel.org for the full source.
