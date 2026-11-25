"""Builds crc32.c and checks it against Python's zlib.crc32 on the lab's input files."""
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
exe = HERE / ("crc32.exe" if sys.platform == "win32" else "crc32")
subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-o", str(exe), str(HERE / "crc32.c")], check=True)

files = [ROOT / "input" / "Daily_Loan_Manifest.xlsx", *sorted((ROOT / "input" / "documents").glob("*.pdf"))[:5], HERE / "crc32.c"]
bad = 0
for f in files:
    out = subprocess.run([str(exe), str(f)], capture_output=True, text=True, check=True).stdout.split()[0]
    expected = f"{zlib.crc32(f.read_bytes()) & 0xFFFFFFFF:08x}"
    ok = out == expected
    bad += not ok
    print(("PASS" if ok else "FAIL"), out, expected, f.name)
sys.exit(1 if bad else 0)
