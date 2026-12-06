#!/usr/bin/env python3
"""verify_ble.py — cross-check .ble production files against firmware parameter structs.

For every .ble file in the given folder:
  * parse `write <index> <subindex> <value>` commands
  * object 7xxx commands must satisfy  index == 7000 + offset  where offset comes
    from the firmware BLE_0x_Struct_*.c offset tables in src/LXM16D_PLUS
  * for 03 power-stage files with a known power class, every written value must
    equal the firmware default value table for that class (complete coverage both ways)
  * for 02 device-name files, the decoded strings must equal the expected
    vendor / device / model / EAN strings
  * framing: login + access level + save-EEPROM present

Usage:
  py verify_ble.py <ble_folder> [--src <repo_root>]

Exit code: 0 = all files PASS, 1 = FAIL found, 2 = usage error.
"""

import argparse
import os
import re
import sys

# ---------------------------------------------------------------- firmware side

FW_STRUCT_DIR = os.path.join("src", "LXM16D_PLUS", "prog", "_Prd015", "BLE_C")

# 03 power-stage filename fragment -> firmware default-value array suffix
POWER_FILE_CLASS = {
    "220V_1A": "100W",
    "220V_2A": "200W",
    "220V_3A": "400W",
    "220V_6A": "750W",
    "220V_8A": "1000W",
    "220V_10A": "1500W",
    "220V_15A": "2000W",
    "220V_20A": "3000W",
    "220V_35A": "5000W",
}

# 02 file: OD object 1 subindex -> ParamManuStruct offset and expected string source
NAME_SUBINDEX = {
    30: (0, "vendor"), 31: (2, "vendor"), 32: (4, "vendor"), 33: (6, "vendor"), 34: (8, "vendor"),
    18: (140, "pname"), 19: (142, "pname"), 20: (144, "pname"), 21: (146, "pname"),
    35: (10, "mname"), 36: (12, "mname"), 37: (14, "mname"), 38: (16, "mname"),
    43: (160, "product"), 44: (162, "product"), 45: (164, "product"), 46: (166, "product"),
}

VENDOR_STRING = "Schneider Electric  "  # 20 chars, 5 x UINT32

# device-name string per product family (first 6 chars of P/N)
DEVICE_NAME = {
    "LXM18E": "Lexium 18E      ",
    "LXM18P": "Lexium 16       ",
}

# ---------------------------------------------------------------- parsing helpers


def strip_c_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def parse_c_int_array(text, name):
    """Return list of ints for the C array `name[] = { ... };`."""
    m = re.search(re.escape(name) + r"\s*\[\s*\]\s*=\s*\{(.*?)\};", text, flags=re.S)
    if not m:
        return None
    body = strip_c_comments(m.group(1))
    return [int(t, 16) if t.lower().startswith("0x") else int(t, 10)
            for t in re.findall(r"0x[0-9a-fA-F]+|\b\d+\b", body)]


def parse_ble_writes(path):
    """Return [(index, subindex, value_int, line_no)] for all `write` commands."""
    writes = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for no, line in enumerate(f, 1):
            m = re.match(r"\s*write\s+(\d+)\s+(\d+)\s+(0x[0-9a-fA-F]+|\d+)\b", line)
            if m:
                idx, sub = int(m.group(1)), int(m.group(2))
                val = int(m.group(3), 16) if m.group(3).lower().startswith("0x") else int(m.group(3), 10)
                writes.append((idx, sub, val, no))
    return writes


def decode_string_from_u32(parts):
    """Reassemble an ASCII string from big-endian UINT32 writes (reversed per part)."""
    out = []
    for v in parts:
        for shift in (24, 16, 8, 0):
            ch = (v >> shift) & 0xFF
            out.append(chr(ch) if 0x20 <= ch < 0x7F else ".")
    return "".join(out)


def encode_string(s):
    """ASCII string -> list of big-endian UINT32 (padded with spaces to multiple of 4)."""
    while len(s) % 4:
        s += " "
    return [sum(ord(s[i + k]) << (8 * (3 - k)) for k in range(4)) for i in range(0, len(s), 4)]


# ---------------------------------------------------------------- check functions


def load_fw_tables(src_root):
    struct_dir = os.path.join(src_root, FW_STRUCT_DIR)
    if not os.path.isdir(struct_dir):
        sys.exit(f"firmware BLE struct dir not found: {struct_dir}")

    tables = {"offset": {}, "values": {}}  # values: file-id -> {class -> [..]}
    for fname in sorted(os.listdir(struct_dir)):
        if not fname.endswith(".c"):
            continue
        with open(os.path.join(struct_dir, fname), "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        fid = re.match(r"BLE_(\d+)_Struct", fname).group(1)
        offs = parse_c_int_array(text, f"BLE_{fid}_ParamOffset")
        if offs is None:
            sys.exit(f"offset array not found in {fname}")
        tables["offset"][fid] = offs
        classes = {}
        for vm in re.finditer(r"BLE_\d+_ParamValue(_\w+)?", text):
            name = vm.group(0)
            if name + "[]" not in text:
                continue
            vals = parse_c_int_array(text, name)
            if vals is not None:
                key = (vm.group(1) or "").lstrip("_")  # "" for the single-array files
                classes[key] = vals
        tables["values"][fid] = classes
    return tables


def check_03(path, tables, errors):
    fid = "03"
    offs = tables["offset"][fid]
    class_ = None
    for frag, cls in POWER_FILE_CLASS.items():
        if frag in os.path.basename(path):
            class_ = cls
            break
    expected = tables["values"][fid].get(class_) if class_ else None

    writes = parse_ble_writes(path)
    written = {}  # offset -> value
    framing_ok = has_login(writes)
    for idx, sub, val, no in writes:
        if idx == 1 or idx == 4:
            continue
        if not (7000 <= idx <= 7999):
            errors.append(f"  line {no}: unexpected object index {idx}")
            continue
        offset = idx - 7000
        if offset not in offs:
            errors.append(f"  line {no}: index {idx} -> offset {offset} not in firmware offset table")
            continue
        written[offset] = val
        k = offs.index(offset)
        if expected is not None and val != expected[k]:
            errors.append(f"  line {no}: index {idx} value {val:#x} != firmware default {expected[k]:#x}")

    if expected is not None:
        for k, offset in enumerate(offs):
            if offset not in written:
                errors.append(f"  missing write for offset {offset} (firmware value {expected[k]})")
    if not framing_ok:
        errors.append("  missing login / save-EEPROM framing")
    return expected is not None


def check_01(path, tables, errors):
    fid, key = "01", ""
    offs = tables["offset"][fid]
    expected = tables["values"][fid].get(key)
    writes = parse_ble_writes(path)
    if not has_login(writes):
        errors.append("  missing login / save-EEPROM framing")
    for idx, sub, val, no in writes:
        if idx == 1 or idx == 4:
            continue
        offset = idx - 7000
        if offset not in offs:
            errors.append(f"  line {no}: index {idx} -> offset {offset} not in firmware offset table")
            continue
        k = offs.index(offset)
        if expected is not None and val != expected[k]:
            errors.append(f"  line {no}: index {idx} value {val} != firmware default {expected[k]}")


def check_04(path, tables, errors):
    fid, key = "04", ""
    offs = tables["offset"][fid]
    expected = tables["values"][fid].get(key)
    writes = parse_ble_writes(path)
    if not has_login(writes, require_commissioning=False):
        errors.append("  missing login / save-EEPROM framing")
    for idx, sub, val, no in writes:
        if idx == 1 or idx == 4:
            continue
        # the 04 file uses the signed-32-bit OD area (7500+offset) for INT32 entries
        if 7700 <= idx <= 7799:
            offset = idx - 7500
        elif 7000 <= idx <= 7999:
            offset = idx - 7000
        else:
            errors.append(f"  line {no}: unexpected object index {idx}")
            continue
        if offset not in offs:
            errors.append(f"  line {no}: index {idx} -> offset {offset} not in firmware offset table")
            continue
        k = offs.index(offset)
        if expected is not None and val != expected[k]:
            errors.append(f"  line {no}: index {idx} value {val} != firmware default {expected[k]}")


def check_02(path, tables, errors):
    fid = "02"
    offs = tables["offset"][fid]
    writes = parse_ble_writes(path)
    if not has_login(writes):
        errors.append("  missing login / save-EEPROM framing")

    # expected strings
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        header = [next(f).strip() for _ in range(3)]
    pn = header[1].lstrip("# ").strip() if len(header) > 1 else None
    family = pn[:6] if pn else ""
    device = DEVICE_NAME.get(family)
    if device is None:
        errors.append(f"  no device-name rule for family '{family}' (P/N {pn})")
        device = None

    got = {}
    for idx, sub, val, no in writes:
        if idx == 4:
            continue
        if idx == 1:
            if sub in NAME_SUBINDEX:
                offset, kind = NAME_SUBINDEX[sub]
                if offset not in offs:
                    errors.append(f"  line {no}: subindex {sub} -> offset {offset} not in firmware offset table")
                    continue
                got.setdefault(kind, {})[sub] = val
                continue
            # framing lines (subindex 10 login / 11 access level) are checked by has_login
            continue
        if not (7000 <= idx <= 7999):
            errors.append(f"  line {no}: unexpected object index {idx}")
            continue
        offset = idx - 7000
        if offset not in offs:
            errors.append(f"  line {no}: index {idx} -> offset {offset} not in firmware offset table")

    def decode(kind, subs):
        parts = [got.get(kind, {}).get(s) for s in subs]
        return decode_string_from_u32(parts) if all(p is not None for p in parts) else None

    vendor = decode("vendor", (30, 31, 32, 33, 34))
    mname = decode("mname", (35, 36, 37, 38))
    product = decode("product", (43, 44, 45, 46))
    pname = decode("pname", (18, 19, 20, 21))

    if vendor != VENDOR_STRING:
        errors.append(f"  vendor string {vendor!r} != expected {VENDOR_STRING!r}")
    if mname is not None and pn is not None and mname.rstrip() != pn:
        errors.append(f"  model name {mname.rstrip()!r} != P/N {pn!r}")
    if product is not None and (len(product.rstrip()) != 13 or not product.rstrip().isdigit()):
        errors.append(f"  EAN code {product.rstrip()!r} is not 13 digits")
    if device is not None and pname != device:
        errors.append(f"  device name {pname!r} != expected {device!r}")


def has_login(writes, require_commissioning=True):
    by_idx = {}
    for idx, sub, val, _ in writes:
        by_idx.setdefault(idx, {}).setdefault(sub, val)
    login = (by_idx.get(1, {}).get(10) == 3) or (not require_commissioning)
    level = by_idx.get(1, {}).get(11) == 0x54455354
    saved = any(i == 4 and s == 3 for i, s, _, _ in writes)
    return login and level and saved


# ---------------------------------------------------------------- main


def main():
    ap = argparse.ArgumentParser(description="cross-check .ble files against firmware structs")
    ap.add_argument("ble_folder")
    ap.add_argument("--src", default=None, help="repo root containing src/LXM16D_PLUS")
    args = ap.parse_args()

    if args.src:
        src_root = args.src
    else:
        src_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    tables = load_fw_tables(src_root)

    files = sorted(f for f in os.listdir(args.ble_folder)
                   if f.lower().endswith(".ble") and os.path.isfile(os.path.join(args.ble_folder, f)))

    n_pass = n_fail = 0
    for f in files:
        path = os.path.join(args.ble_folder, f)
        errors = []
        base = f.lower()
        if base.startswith("01_"):
            check_01(path, tables, errors)
            tag = "01 controller"
        elif base.startswith("02_"):
            check_02(path, tables, errors)
            tag = "02 device name"
        elif base.startswith("03_"):
            known = check_03(path, tables, errors)
            tag = "03 power-stage" if known else "03 power-stage (custom class, offsets only)"
        elif base.startswith("04_"):
            check_04(path, tables, errors)
            tag = "04 calibration"
        else:
            errors.append("  unknown file family (not 01/02/03/04)")
            tag = "unknown"

        if errors:
            n_fail += 1
            print(f"FAIL {f}  [{tag}]")
            for e in errors:
                print(e)
        else:
            n_pass += 1
            print(f"PASS {f}  [{tag}]")

    print(f"\n{len(files)} files: {n_pass} PASS, {n_fail} FAIL")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()