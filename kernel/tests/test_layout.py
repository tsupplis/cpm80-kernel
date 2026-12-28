"""Verify the absolute H86 modules and their placement in the CP/M-80 image."""
from pathlib import Path
import sys

# GENCMD loads CODE at physical 0051h:0000. On an 80 KiB machine the
# 64 KiB guest bank begins at 4000h. Only the optional ZCORE interpreter
# may occupy the following 4 KiB. It runs only with at least 84 KiB RAM.
BANK = 0x4000 - 0x510
EOF = b":00000001FF"


def check_module(path, merged, code):
    """Check record framing, addresses, payloads and the one-module EOF."""
    data = path.read_bytes().partition(b"\x1a")[0].splitlines()
    if not data or data[-1] != EOF:
        raise SystemExit(f"{path}: missing H86 end record")

    low, high = (BANK, BANK + 4096) if path.name == "zcore.h86" else (0x1900, BANK)
    start, end = high, 0
    for number, line in enumerate(data[:-1], 1):
        source = f"{path}:{number}"
        try:
            record = bytes.fromhex(line[1:].decode("ascii"))
        except ValueError:
            raise SystemExit(f"{source}: invalid H86 digits")
        if not line.startswith(b":") or len(record) < 5 or len(record) != record[0] + 5:
            raise SystemExit(f"{source}: invalid H86 framing or length")
        if sum(record) % 256:
            raise SystemExit(f"{source}: bad checksum")
        if next(merged, None) != line:
            raise SystemExit(f"cpm80k.h86: missing or changed record from {source}")

        # Type 03h specifies an entry point and consumes no CODE bytes.
        if record[3] == 3:
            continue
        if record[3] != 0x81:
            raise SystemExit(f"{source}: unexpected record type {record[3]:02X}")
        address = int.from_bytes(record[1:3], "big")
        stop = address + record[0]
        if not low <= address < stop <= high:
            raise SystemExit(f"{source}: outside {low:04X}h..{high - 1:04X}h")
        if code[address:stop] != record[4:-1]:
            raise SystemExit(f"cpm80.sys: data differs from {source} at {address:04X}h")
        start, end = min(start, address), max(end, stop)
    if start >= end:
        raise SystemExit(f"{path}: no CODE records")
    return start, end


# The 128-byte CMD header precedes the cold-start copy. PCPORTS owns
# offset 1900h onward. The copy must fit entirely below that boundary.
code = Path("cpm80.sys").read_bytes()[128:]
core = Path("core80.bin").read_bytes()
if not 0 < len(core) <= 0x1900 or not code.startswith(core):
    raise SystemExit("cpm80.sys: incorrect cold-start copy of core80.bin")

# The PC scan table is followed by the mode and width bytes, then ten
# programmable 20-byte expansions. Home starts the navigation entries.
scans = b"SRQPOMKIHGDCBA@?>=<;"
keys = code.index(scans) + len(scans) + 2
if code[keys:keys+200] != bytes(200) or code[keys+200:keys+203] != b"\x1bH\0":
    raise SystemExit("cpm80.sys: expected empty F1-F10 followed by Home")

merged = iter(Path("cpm80k.h86").read_bytes().splitlines())
spans = []
for name in sys.argv[1:]:
    start, end = check_module(Path(name), merged, code)
    # Gaps inside a module are reserved. Adjacent spans may touch.
    for lo, hi, other in spans:
        if start < hi and lo < end:
            raise SystemExit(f"{name} overlaps {other} at {max(lo, start):04X}h")
    spans.append((start, end, name))
if list(merged) != [EOF]:
    raise SystemExit("cpm80k.h86: expected a single final end record")
print(f"PASS cpm80.sys: {len(spans)} native modules and {len(core)} cold-start bytes")
