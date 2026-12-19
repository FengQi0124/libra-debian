# libra-debian

Cloud build recipe for Xiaomi Mi 4C (MSM8992 / libra) Debian 13 + Xfce images
with performance optimizations applied on top of
`dys0re/linux-libra` branch `bringup/libra-adreno418`.

The GitHub Actions workflow in `.github/workflows/build.yml`:

1. downloads the upstream kernel source at a pinned commit,
2. applies the optimization patches in `patches/`,
3. downloads the OEM MIUI 6.1.7 fastboot ROM to obtain `boot.img`,
   `system.img`, `NON-HLOS.bin` and `BTFM.bin`,
4. builds the kernel, modules and DTB (`tools/libra/scripts/build-libra.sh`),
5. builds the Debian trixie arm64 Xfce rootfs and the Adreno 418 Mesa driver
   inside a 4 GiB F2FS image (`tools/libra/scripts/build-debian-rootfs.sh`),
6. packs `boot-libra-alpine-drm.img` and `rootfs-libra-debian.img`
   (`tools/libra/scripts/build-debian-boot.sh`),
7. uploads both images as workflow artifacts.

## Optimization patches

- `01-thermal-70c-idle-poll.patch`: passive CPU throttling starts at 70 C
  instead of 60 C (10 C hysteresis, 115 C critical unchanged); idle thermal
  polling 250 ms -> 1000 ms; passive polling stays at 250 ms.
- `02-gpu-full-opp-plan.patch`: full MSM8992 OEM Adreno 418 OPP plan
  (27/180/300/367/450/490/600 MHz) instead of 180/300 MHz only.
- `03-cpufreq-50mv-fast-response.patch`: default to the handset-validated
  uniform -50 mV CPU offset (instead of the untested split -100 mV profile)
  and set `transition_delay_us = 1000` so schedutil reacts in 1 ms instead
  of 4.5 ms.
- `04-config-sched-preempt-zram.patch`: `CONFIG_SCHED_MC=y`,
  `CONFIG_SCHED_AUTOGROUP=y`, `CONFIG_PREEMPT=y`, `CONFIG_SWAP=y`,
  `CONFIG_ZRAM=y`, LZ4 zram backend/default.
- `05-rootfs-zram-tune.patch`: `libra-zram.service` (zram0 sized to half of
  RAM, LZ4, swap priority 100), `vm.swappiness=100`, `vm.page-cluster=0`,
  installs `libra-performance-tune` runtime helper, enables the service in
  `libra-finalize-rootfs`.

Note: `CONFIG_PREEMPT=y` changes the module vermagic. The new boot image
must be paired with the matching modules installed by the rebuilt rootfs
image; do not mix the new boot image with an older rootfs.

## Flashing (after downloading both artifacts)

Phone in lk2nd fastboot mode, both files in the current directory:

```
fastboot flash userdata rootfs-libra-debian.img
fastboot boot boot-libra-alpine-drm.img
```

First `fastboot boot` only; it does not replace the installed boot
partition. Once the system works, make it permanent with:

```
fastboot flash boot boot-libra-alpine-drm.img
fastboot reboot
```

`fastboot flash userdata` wipes userdata.

Runtime tuning (optional, existing boots):

```
sudo libra-performance-tune
```

Factory CPU voltages can be restored with the boot parameter
`qcom_msm8992_cpufreq.voltage_offset_uv=0`.
