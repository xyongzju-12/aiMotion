#!/usr/bin/env python3
"""update_03_xlsm.py — rewrite 03_LXM18H_DeviceConfigs.xlsm Data sheet for LXM18HE.

Reuses the derivation logic in gen_ble_03_he.py (LEVELS + build_known) and fills the
10 HE power-level columns (E..N). Known values are written literally; unknown values
are written as the string "TBD". The legacy VBA project is preserved (keep_vba).

Usage:
  py update_03_xlsm.py
"""

import os
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_ble_03_he as g  # noqa: E402

XLSM = os.path.join(HERE, "BLE_Database", "03_LXM18H_DeviceConfigs.xlsm")
OUT_DIR = os.path.join(HERE, "BLE_Offical")

COLS = list("EFGHIJKLMN")  # 10 power-level columns

# OD index -> written as hex string (matches the official .ble formatting)
HEX_INDEXES = {7108, 7174}


def main():
    wb = openpyxl.load_workbook(XLSM, keep_vba=True)
    ws = wb["Data"]

    bases = {lv["name"]: (g.parse_values(os.path.join(g.TOOLS_BLE, lv["base"])) if lv["base"] else None)
             for lv in g.LEVELS}
    knowns = [g.build_known(lv, bases[lv["name"]]) for lv in g.LEVELS]

    def set_row(r, values):
        for col, v in zip(COLS, values):
            ws[f"{col}{r}"] = v

    # ---- header / drive-param rows ------------------------------------------------
    set_row(2, ["200W", "400W", "750W", "1000W", "1500W", "2000W", "3000W", "5000W", "6000W", "7500W"])
    set_row(4, ["220V", "220V", "220V", "380V", "380V", "380V", "380V", "380V", "380V", "380V"])
    set_row(5, ["1.45A", "2.6A", "4.7A", "3.6A", "5.4A", "8.4A", "12A", "17A", "21A", "27A"])
    set_row(6, ["5.25A", "9.35A", "16.76A", "11A", "16.2A", "25.2A", "36A", "42.5A", "55A", "70A"])
    set_row(8, [f"LXM18HE_{lv['name']}" for lv in g.LEVELS])
    set_row(10, ["01"] * 10)
    set_row(11, ["created for LXM18HE (DRAFT; uiPowerType TBD)"] * 10)
    set_row(13, ["TBD"] * 10)
    set_row(16, [lv["Inom"] for lv in g.LEVELS])
    set_row(17, [lv["Imax"] for lv in g.LEVELS])
    set_row(20, [lv["Inom"] for lv in g.LEVELS])
    set_row(21, [lv["Imax"] for lv in g.LEVELS])

    # ---- parameter rows (C column carries the OD index) ----------------------------
    for r in range(29, 161):
        cval = ws[f"C{r}"].value
        if not isinstance(cval, int):
            continue  # section/comment rows: leave B/C/D text untouched
        vals = []
        for kn in knowns:
            v = kn.get(cval)
            if v is None:
                vals.append("TBD")
            elif cval in HEX_INDEXES:
                vals.append(f"0x{v:04X}")
            else:
                vals.append(v)
        set_row(r, vals)

    # ---- special non-param per-column rows ----------------------------------------
    set_row(52, ["TBD"] * 10)   # power-stage module name (part number) — needs HW
    set_row(154, [750] * 10)    # synchronous speed of induction motor

    # ---- output path for the VBA macro --------------------------------------------
    ws["B6"] = OUT_DIR

    wb.save(XLSM)
    print("saved:", XLSM)


if __name__ == "__main__":
    main()