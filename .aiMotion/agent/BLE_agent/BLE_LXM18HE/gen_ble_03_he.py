#!/usr/bin/env python3
"""gen_ble_03_he.py — generate LXM18HE 03 power-stage .ble files (DRAFT).

Reads the canonical E-series file (03_LXM18_220V_1A_RS01.ble) as the row/comment
template, fills the values that are derivable from DES04 + our discussion, and reuses
the full data from the LXM18H 380V files where the rated currents match exactly
(1.5kW <- 380V_5A, 3kW <- 380V_12A, 7.5kW <- 380V_26A with 26A->27A).

Unknown parameters are emitted as `# TODO(待硬件输入)` comment lines — never as fake
values. These files are DRAFT and must not go to production until the TODO items are
filled by the power/hardware team and `verify_ble.py` passes.

Usage:
  py gen_ble_03_he.py
"""

import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
E_TEMPLATE = os.path.join(ROOT, ".aiMotion", "agent", "BLE_agent", "BLE_LXM18E",
                          "BLE_Offical", "03_LXM18_220V_1A_RS01.ble")
TOOLS_BLE = os.path.join(ROOT, "Tools", "BLE", "BLE_LXM18H")
OUT_DIR = os.path.join(ROOT, ".aiMotion", "agent", "BLE_agent", "BLE_LXM18HE", "BLE_Offical")

SQRT2 = math.sqrt(2)

# ---------------------------------------------------------------- level spec
# name: file tag (rated watts); grid: 220 or 380; Inom/Imax [A]; pnom: internal
# brake continuous power [W] per DES04 6.1.8; base: full-data source file (optional)
LEVELS = [
    dict(name="200W",  grid=220, Inom=1.45, Imax=5.25, pnom=50,  base=None),
    dict(name="400W",  grid=220, Inom=2.6,  Imax=9.35, pnom=50,  base=None),
    dict(name="750W",  grid=220, Inom=4.7,  Imax=16.76, pnom=50, base=None),
    dict(name="1000W", grid=380, Inom=3.6,  Imax=11.0, pnom=80,  base=None),
    dict(name="1500W", grid=380, Inom=5.4,  Imax=16.2, pnom=80,  base="03_LXM18_380V_5A_RS01.ble"),
    dict(name="2000W", grid=380, Inom=8.4,  Imax=25.2, pnom=80,  base=None),
    dict(name="3000W", grid=380, Inom=12.0, Imax=36.0, pnom=80,  base="03_LXM18_380V_12A_RS01.ble"),
    dict(name="5000W", grid=380, Inom=17.0, Imax=42.5, pnom=100, base=None),
    dict(name="6000W", grid=380, Inom=21.0, Imax=55.0, pnom=100, base=None),
    dict(name="7500W", grid=380, Inom=27.0, Imax=70.0, pnom=100, base="03_LXM18_380V_26A_RS01.ble"),
]

# parameters that stay unconfirmed for every level (uiPowerType allocation is an
# owner decision pending the power-board PIC identification ID)
ALWAYS_TODO = {7107, 7096}  # uiPowerType, uiPowerTypeCfg


def peak(amps):
    """uiImax/uiInomPeak = ROUND(I[A] * sqrt(2) * 100), unit 0.01 A."""
    return int(round(amps * SQRT2 * 100))


def parse_values(path):
    """{index: value_int} for all `write` commands in a .ble file."""
    out = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"\s*write\s+(\d+)\s+(\d+)\s+(0x[0-9a-fA-F]+|\d+)\b", line)
            if m:
                idx = int(m.group(1))
                val = int(m.group(3), 16) if m.group(3).lower().startswith("0x") else int(m.group(3), 10)
                out[idx] = val
    return out


def build_known(level, base_vals):
    """Return {index: value} for the level; base_vals is a full reuse source or None."""
    known = {}
    if base_vals is not None:
        known.update(base_vals)
        # DES04 / discussion overrides
        p, n = peak(level["Imax"]), peak(level["Inom"])
        for i in (7024, 7062, 7129, 7131):
            known[i] = p
        for i in (7025, 7063, 7130, 7132):
            known[i] = n
        known[7111] = int(round(level["Inom"] * 10))  # iBinIcont 0.1A
        known[7112] = int(round(level["Imax"] * 10))  # iBinIpeak 0.1A
        known[7037] = 3500   # DES04 380V undervoltage 350 V
        known[7038] = 3600   # DES04 380V quick-stop 360 V
        known[7060] = level["pnom"]
        known[7057] = 3      # 3-phase 380V
    else:
        p, n = peak(level["Imax"]), peak(level["Inom"])
        known.update({
            7108: 1,   # uiPowerDataRev RS01
            7174: 1,   # uiPowerFeatures (Bit0 mains Vpk)
            7024: p, 7062: p, 7129: p, 7131: p,
            7025: n, 7063: n, 7130: n, 7132: n,
            7029: 5000,   # uiI2tps_dt
            7031: 8,      # uiDefpwm 8kHz (DES04 8/16 kHz)
            7037: 1300 if level["grid"] == 220 else 3500,
            7038: 1400 if level["grid"] == 220 else 3600,
            7028: 4500 if level["grid"] == 220 else 8000,
            7035: 4300 if level["grid"] == 220 else 7600,
            7036: 4301 if level["grid"] == 220 else 7601,
            7030: 120,   # uiI2tbal_dt [0.25ms] = 30ms; legacy field, not read by firmware (see README §6.3)
            7060: level["pnom"],
            7180: 8,      # uiEncoderType BiSS-C
            7111: int(round(level["Inom"] * 10)),
            7112: int(round(level["Imax"] * 10)),
            7118: 375,    # iBinSpeedMin
            7119: 938,    # iBinSpeedMax
        })
        if level["grid"] == 380:
            known[7057] = 3
    for i in ALWAYS_TODO:
        known.pop(i, None)
    return known


def emit(level, known):
    os.makedirs(OUT_DIR, exist_ok=True)
    out_name = f"03_LXM18HE_{level['name']}_RS01.ble"
    out_path = os.path.join(OUT_DIR, out_name)

    grid_txt = "1/3~220 Vac" if level["grid"] == 220 else "3~380 Vac"
    base_txt = (f"  (base: {level['base']})" if level["base"] else "")
    lines = [
        "#*******************************************************************************",
        "# DRAFT — 待硬件输入，勿用于生产",
        "# generated by gen_ble_03_he.py  (BLE Expert Agent, 2026-08-19)",
        "#",
        f"#  Module Name: {out_name}",
        f"#  Abstract: LXM18HE power-stage parameter file, {level['name']}, {grid_txt}{base_txt}",
        f"#  Rated current: {level['Inom']} A / max {level['Imax']} A (DES04 6.1.4)",
        "#  Revision Index 01",
        "#  Comment: derived from LXM18H_DES04 + LXM18E / LXM18H 380V references;",
        "#           TODO lines need power/hardware team input before production.",
        "#*******************************************************************************",
        "",
    ]

    todo_names = []
    with open(E_TEMPLATE, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"(\s*write\s+)(\d+)(\s+)(\d+)(\s+)(0x[0-9a-fA-F]+|\d+)(\s*#\s*)(.*)", line)
            if not m:
                continue  # skip header/comments of template (we wrote our own header)
            idx = int(m.group(2))
            sub = int(m.group(4))
            comment = m.group(8).rstrip()
            if idx < 7000:
                # login (1 10/11) and factory/save (4 2/4 3) framing lines
                val = int(m.group(6), 16) if m.group(6).lower().startswith("0x") else int(m.group(6), 10)
                lines.append(f"write {idx} {sub} {m.group(6)}   # {comment}")
                continue
            if idx in known:
                val = known[idx]
                if m.group(6).lower().startswith("0x"):
                    vstr = f"0x{val:04X}"
                else:
                    vstr = str(val)
                lines.append(f"write {idx} {sub} {vstr}   # {comment}")
            else:
                name = comment.split(";")[0].split(",")[0].strip()
                todo_names.append(name)
                lines.append(f"# TODO(待硬件输入): {comment}")

    # end marker like the official files
    lines += ["", "#-end-", ""]

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))

    print(f"{out_name:32s}  writes={len([k for k in known if k >= 7000]):3d}  TODO={len(todo_names):2d}")
    return out_path, todo_names


def main():
    bases = {}
    for lv in LEVELS:
        bases[lv["name"]] = parse_values(os.path.join(TOOLS_BLE, lv["base"])) if lv["base"] else None

    for lv in LEVELS:
        known = build_known(lv, bases[lv["name"]])
        out_path, todo = emit(lv, known)
        if todo:
            print(f"      missing: {', '.join(dict.fromkeys(todo))}")

    print(f"\noutput dir: {OUT_DIR}")


if __name__ == "__main__":
    main()