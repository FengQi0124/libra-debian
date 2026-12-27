# libra-debian

小米 4C（MSM8992 / libra）的 Debian 13 + Xfce 系统镜像，基于 [dys0re/linux-libra](https://github.com/dys0re/linux-libra) 上游 `6143355` 构建，未打本地性能补丁。

## 下载

从 Releases 下载唯一的卡刷包 `libra-debian-upstream-twrp.zip`。

一个 zip 已包含完整启动链，无需再单独刷 lk2nd：

- `boot.img`：`lk2nd` @0 + Debian 内核/initrd/DTB @512K
- `userdata.img.gz`：4 GiB F2FS 的 Debian 13 + Xfce rootfs

## 刷机

1. 手机进 TWRP。
2. 把 zip 放到**外置 SD 卡**，或用 **ADB Sideload**（不能放内部存储，否则刷 userdata 时会把 zip 一起擦掉）。
3. 刷入该 zip，重启进 Debian。

启动链：原厂 LK → `lk2nd` → Debian boot.img → rootfs。

## 已知限制

- 音频、传感器、OTG 主机模式不可用
- 触屏仅支持 Synaptics RMI4（0x70）；更换过 Atmel mXT336t（0x4a）外屏的机器触屏无反应
- 可用 USB 串口（CDC ACM `ttyGS0`）访问 shell，或启动 x11vnc + noVNC 远程控制桌面
- 联网用 NetworkManager（`nmtui`）

## 注意

刷入会清空 userdata，请先备份。
