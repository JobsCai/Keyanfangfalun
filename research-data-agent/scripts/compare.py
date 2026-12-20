"""Audit numeric pairs in an existing table. Python 3.10+, standard library."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

DEMO = b"id,reference,candidate\nA,10,11\nB,12,10\nC,15,15\nD,18,\n"

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", nargs="?", type=Path)
    ap.add_argument("--key", default="id")
    ap.add_argument("--reference", default="reference")
    ap.add_argument("--candidate", default="candidate")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    raw = a.input.read_bytes() if a.input else DEMO
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    fields = reader.fieldnames or []
    cols = [a.key, a.reference, a.candidate]
    if len(set(fields)) != len(fields) or len(set(cols)) != 3 or not set(cols) <= set(fields):
        ap.error("Expected distinct key, reference and candidate columns with unique headers")
    seen, valid, flagged = set(), [], []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            ap.error(f"Column count mismatch at line {line}")
        k, x, y = [row[c].strip() for c in cols]
        if not k or k in seen:
            ap.error(f"Missing or duplicate key at line {line}")
        seen.add(k)
        try:
            diff = float(y) - float(x)
            if not math.isfinite(diff):
                raise ValueError
        except ValueError:
            flagged.append([line, k, x, y, "missing" if not x or not y else "invalid"])
            continue
        valid.append([line, k, x, y, diff])
    n = len(valid)
    ds = [r[-1] for r in valid]
    result = dict(source=a.input.name if a.input else "synthetic demo", sha256=hashlib.sha256(raw).hexdigest(),
                  key=a.key, reference=a.reference, candidate=a.candidate, difference="candidate - reference",
                  valid=n, excluded=len(flagged), MAE=math.fsum(abs(x)/n for x in ds) if n else None,
                  RMSE=math.hypot(*(x/math.sqrt(n) for x in ds)) if n else None)
    report = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if a.out:
        a.out.mkdir(parents=True, exist_ok=False)
        for fname, rows, col in [("pairs.csv",valid,"difference"),("excluded.csv",flagged,"reason")]:
            with (a.out/fname).open("x", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["source_line","key","reference","candidate",col])
                writer.writerows(rows)
        (a.out/"summary.json").write_text(report, encoding="utf-8")
    print(report)

if __name__ == "__main__":
    main()
