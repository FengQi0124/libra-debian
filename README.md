# libra-debian

小米 4C（MSM8992 / libra）的 Debian 13 + Xfce 可刷机镜像。

本项目**基于上游 [dys0re/linux-libra](https://github.com/dys0re/linux-libra)（commit `6143355`）构建**：内核、rootfs、Mesa/GPU 驱动、启动链全部来自上游，本仓库只负责用 GitHub Actions 自动编译打包，并额外加了一个 **Atmel mXT336t 触屏驱动**（针对更换过外屏、触控 IC 为 `0x4a` 的机器）。除此之外没有改动上游代码。

## 登录账号

| 项目 | 值 |
|---|---|
| 用户名 | `libra` |
| 密码 | `libra` |
| root | 已锁定，不能直接用 root 登录 |
| SSH | 允许 `libra` 密码登录，端口 22 |

桌面会自动登录到 `libra` 用户。串口 CDC ACM（`ttyGS0`）也提供 shell。

## 下载与刷机

从 [Releases](https://github.com/FengQi0124/libra-debian/releases) 下载唯一的卡刷包 `libra-debian-upstream-twrp.zip`。一个 zip 已包含完整启动链，无需单独刷 lk2nd：

- `boot.img`：`lk2nd` @0 + Debian 内核 / initrd / DTB @512K
- `userdata.img.gz`：4 GiB F2FS 的 Debian 13 + Xfce rootfs

刷机步骤：

1. 手机进 TWRP。
2. 把 zip 放到**外置 SD 卡**，或用 **ADB Sideload**（不能放内部存储，否则刷 userdata 时会把 zip 一起擦掉）。
3. 刷入该 zip，重启进 Debian。

> 启动链：原厂 LK → `lk2nd` → Debian boot.img → rootfs。刷入会清空 userdata，请先备份。

## 触屏驱动

上游只支持 Synaptics RMI4（`0x70`）。更换过外屏的 libra 可能改用 Atmel mXT336t（`0x4a`），原版内核下触屏无反应。本构建把 `atmel_mxt_ts` 以**内核模块**方式编入 initrd，开机自动加载，并加入对应的设备树节点与 X11 触摸坐标校准，桌面和登录界面都能正常触摸。

## 远程桌面

系统内置 noVNC：USB 网络就绪后，浏览器访问 `http://<手机IP>:6080` 即可操作桌面（无需密码）。

需要说明：noVNC 目前**不够稳定**，画面偶发不刷新或黑一下，但键鼠 / 触摸输入正常，整体偏卡。这是已知问题，暂未处理；日常建议优先直接用屏幕，或配合 USB 串口 shell。

## 联网

- WiFi：NetworkManager（`nmtui` 或桌面网络面板）
- USB 串口：`/dev/ttyACM0` / `ttyGS0`，USB 网络 `192.168.7.2`

## 已知限制

- **3.5mm 耳机孔不可用**（内核未编声卡 codec）；**蓝牙耳机可用**（A2DP 数字音频直连耳机，不依赖板载声卡）
- 传感器、OTG 主机模式不可用
- noVNC 画面刷新不稳定、偏卡（见上）
- 屏幕旋转在 X11 下会黑屏，请保持竖屏使用

## 构建

本仓库通过 GitHub Actions 自动构建，无需本地 Linux 环境。修改 `.github/workflows/build.yml`、`boot/` 或 `overlay/` 后推送即触发，也可在 Actions 页面手动 `Run workflow`。产物自动发布到 `twrp-upstream` Release。

---

上游项目：[dys0re/linux-libra](https://github.com/dys0re/linux-libra) · 内核版本 6.12.112 · Debian 13 trixie
