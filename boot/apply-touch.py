#!/usr/bin/env python3
"""Enable the modular Atmel mXT336t touch driver for replaced libra panels.

Upstream linux-libra only ships Synaptics RMI4 at I2C 0x70. Mi 4C panels
replaced with an Atmel mXT336t answer at 0x4a instead. We add the matching
DT node and enable the driver as a module (=m) so CONFIG_FW_LOADER stays =m
and the rootfs firmware_class.ko never collides with a built-in symbol.
"""
import sys
from pathlib import Path

ws = Path(sys.argv[1]).resolve()

cfg = ws / "cfg" / "msm8992-libra.config"
s = cfg.read_text()
assert "CONFIG_TOUCHSCREEN_ATMEL_MXT" not in s
anchor = "CONFIG_RMI4_F34=n\n"
assert s.count(anchor) == 1
s = s.replace(
    anchor,
    anchor + "CONFIG_INPUT_TOUCHSCREEN=y\nCONFIG_TOUCHSCREEN_ATMEL_MXT=m\n",
)
cfg.write_text(s)
print("enabled CONFIG_INPUT_TOUCHSCREEN=y, CONFIG_TOUCHSCREEN_ATMEL_MXT=m")

dts = ws / "linux" / "arch" / "arm64" / "boot" / "dts" / "qcom" / "msm8992-xiaomi-libra.dts"
s = dts.read_text()
anchor = "\t\trmi4-f12@12 {\n\t\t\treg = <0x12>;\n\t\t\tsyna,sensor-type = <1>;\n\t\t};\n\t};\n};"
assert s.count(anchor) == 1, f"anchor count={s.count(anchor)}"
node = (
    "\n\t/* Atmel mXT336t (Biel/Sharp panels) at 0x4a, aligned with factory x11 DTB. */"
    "\n\tatmel_mxt_ts@4a {"
    '\n\t\tcompatible = "atmel,maxtouch";'
    "\n\t\treg = <0x4a>;"
    "\n\t\tinterrupt-parent = <&tlmm>;"
    "\n\t\tinterrupts = <61 IRQ_TYPE_LEVEL_LOW>;"
    "\n\t\treset-gpios = <&tlmm 60 GPIO_ACTIVE_HIGH>;"
    "\n\t\tvdda-supply = <&touch_vdd>;"
    "\n\t\tvdd-supply = <&touch_vio>;"
    '\n\t\tpinctrl-names = "default";'
    "\n\t\tpinctrl-0 = <&touch_default>;"
    "\n\t};"
    "\n};"
)
dts.write_text(s.replace(anchor, anchor[:-2] + node))
print("added atmel_mxt_ts@4a node to &blsp1_i2c2")
