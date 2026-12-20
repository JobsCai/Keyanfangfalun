import csv
import math
import sys

def check(path):
    with open(path, encoding="utf-8-sig", newline="") as src:
        rows = [(float(r["Hz"]), float(r["dB_vs_10MHz"])) for r in csv.DictReader(src)]
    if not rows or rows[0][0] != 1e7 or abs(rows[0][1]) > 1e-6:
        raise ValueError("Missing 10 MHz reference at 0 dB")
    if any(f <= 0 or not math.isfinite(f) or not math.isfinite(y) for f,y in rows):
        raise ValueError("Invalid frequency or response")
    if any(a[0] >= b[0] for a,b in zip(rows, rows[1:])):
        raise ValueError("Expected unique increasing frequencies")
    target = 20 * math.log10(1 / math.sqrt(2))
    for (f1,y1),(f2,y2) in zip(rows, rows[1:]):
        if y1 > target >= y2:
            freq = f1 * (f2/f1) ** ((target-y1)/(y2-y1))
            return f"{freq/1e6:.4f} MHz relative to 10 MHz; bracket {f1:g} to {f2:g} Hz"
    return "NO_CROSSING: bandwidth unavailable"

if __name__ == "__main__":
    print(check(sys.argv[1]))
