# libra-debian

小米 4C（MSM8992 / libra）的 Debian 13 + Xfce 系统镜像，基于 dys0re/linux-libra 的 `bringup/libra-adreno418` 分支构建，附带性能优化补丁。

## 最新构建

- 构建时间：2026-12-20 18:24:15（UTC+8）
- 构建状态：成功
- 构建记录：https://github.com/FengQi0124/libra-debian/actions/runs/50609736777

## 下载

从 Releases 页面下载两个镜像：

- `boot-libra-alpine-drm.img`（约 13 MB）：内核 + initrd + Mesa/DRM 驱动
- `rootfs-libra-debian.img`（约 2 GB）：Debian 13 + Xfce 完整系统，4 GiB F2FS 镜像

下载得到的是 zip 压缩包，解压后得到上述 `.img` 文件。

## 已知限制

- 音频无法驱动
- 传感器无法驱动

## 刷机

手机进入 lk2nd fastboot 模式，将两个 img 放在当前目录：

```
fastboot flash userdata rootfs-libra-debian.img
fastboot boot boot-libra-alpine-drm.img
```

首次仅用 `fastboot boot` 临时启动。确认系统正常后再永久固化：

```
fastboot flash boot boot-libra-alpine-drm.img
fastboot reboot
```

## 注意事项

- `fastboot flash userdata` 会清空 userdata，请先备份数据。
- 本 boot 必须搭配本次的 rootfs：性能优化补丁启用了 `CONFIG_PREEMPT=y`，改变了模块 vermagic，不能与旧 rootfs 混用。
- 恢复出厂 CPU 电压可加启动参数 `qcom_msm8992_cpufreq.voltage_offset_uv=0`。

## 校验

`debian-SHA256SUMS` 提供两个镜像的 SHA256 校验值，`debian-package-manifest.tsv` 为 rootfs 软件包清单。
