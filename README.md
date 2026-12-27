# libra-debian

小米 4C（MSM8992 / libra）的 Debian 13 + Xfce 卡刷包。

**基于上游 [dys0re/linux-libra](https://github.com/dys0re/linux-libra)（commit `6143355`）编译**：内核、rootfs、GPU 驱动、启动链均来自上游。我只做了编译打包，并额外加了一个 Atmel 触屏驱动，未改动上游其余代码

**编译日期：2026-12-27**

## 登录账号

| 项目 | 值 |
|---|---|
| 用户名 | `libra` |
| 密码 | `libra` |
| SSH | 允许 `libra` 密码登录，端口 22 |

桌面自动登录到 `libra`，串口 CDC ACM（`ttyGS0`）也提供 shell

## 下载与刷机

从 [Releases](https://github.com/FengQi0124/libra-debian/releases) 下载唯一的卡刷包 `libra-debian-upstream-twrp.zip`。一个 zip 已包含完整启动链，无需单独刷 lk2nd：

- `boot.img`：`lk2nd` @0 + Debian 内核 / initrd / DTB @512K
- `userdata.img.gz`：4 GiB F2FS 的 Debian 13 + Xfce rootfs

步骤：

1. 用 **U 盘（OTG）** 把 zip 导进 TWRP，或用 **ADB Sideload** 刷入（不能放内部存储，否则刷 userdata 时会把 zip 一起擦掉）。
2. 刷入该 zip，重启进 Debian

> 启动链：原厂 LK → `lk2nd` → Debian boot.img → rootfs。刷入会清空 userdata，记得备份喵

## 触屏

额外加入了 Atmel 触屏驱动，开机自动加载，并配好 X11 触摸坐标校准，桌面和登录界面都能触摸（鬼知道我弄这玩意弄了多久😭）

## 远程桌面

系统内置 noVNC：USB 网络就绪后，浏览器访问 `http://<手机IP>:6080` 即可操作桌面（无需密码）。

noVNC 目前**不太稳定**，画面偶发不刷新或黑一下，键鼠 / 触摸输入正常，整体偏卡 —— 暂不处理。绝对不是懒得弄呢（划掉）

## 联网

- WiFi：NetworkManager（`nmtui` 或桌面网络面板）
- USB 串口：`/dev/ttyACM0` / `ttyGS0`，USB 网络 `192.168.7.2`

## 未测试的功能

摄像头、扬声器、传感器、三大金刚按键、侧边按键等都没实测过，不保证可用，留着自己慢慢试。蓝牙耳机之前测过能播放音乐。
我的卡槽坏了不读卡，没测，估计也不行…

## 构建

通过 GitHub Actions 自动构建，无需本地 Linux 环境。推送 `.github/workflows/build.yml`、`boot/` 或 `overlay/` 后触发，也可在 Actions 页面手动 `Run workflow`。产物发布到 `twrp-upstream` Release。

---

。。。很卡，温控太保守了喵……

新年快乐！
![2027](assets/2027.gif)
