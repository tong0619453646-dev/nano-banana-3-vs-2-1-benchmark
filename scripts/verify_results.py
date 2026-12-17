#!/usr/bin/env python3
"""Summarize and verify sanitized benchmark JSONL logs."""
import json, pathlib, statistics

data_dir = pathlib.Path(__file__).resolve().parent.parent / "data"
r1 = [json.loads(l) for l in (data_dir / "round1_results.jsonl").read_text().splitlines() if l.strip()]
r2 = [json.loads(l) for l in (data_dir / "round2_expanded_results.jsonl").read_text().splitlines() if l.strip()]

print(f"Round 1 records: {len(r1)} (6 negative 400 checks + 9 async jobs)")
print(f"Round 2 records: {len(r2)} (12 paired 1K T2I + Edit runs)")
for model in ("nano-banana-3", "nano-banana-2.1"):
    rows = [r for r in r2 if r["model"] == model and r.get("status") == "completed"]
    times = [r["elapsed_s"] for r in rows]
    print(f"  {model}: {len(rows)}/12 completed, median={statistics.median(times):.2f}s, min={min(times):.2f}s, max={max(times):.2f}s")
