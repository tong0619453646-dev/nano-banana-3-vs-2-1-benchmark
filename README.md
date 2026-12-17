# Nano Banana 3 vs Nano Banana 2.1 — Reproducible API Benchmark Archive

Public, sanitized benchmark logs, SHA-256 output manifests, and runnable scripts backing our comparison article:
[Nano Banana 3 vs Nano Banana 2.1: Layers, SVG, and Edit Tests](https://apiko.app/blog/nano-banana-3-vs-nano-banana-2-1).

- **Date run:** December 17, 2026
- **Gateway tested:** `https://api.apiko.app/v1` (`/v1/images/generations`, `/v1/images/edits`, `/v1/tasks/{id}`)
- **Total requests:** 39 (6 zero-cost `400` validation checks + 33 completed async image jobs across Round 1 and Round 2; 100% completion rate)
- **Total spend:** ~$0.589 USD (catalog flat per-image rates)

## Summary Statistics (Round 2: 12 Paired 1K Runs per Model)

| Metric | `nano-banana-3` | `nano-banana-2.1` |
|---|---|---|
| Completed / attempted | 12 / 12 (100%) | 12 / 12 (100%) |
| End-to-end latency (median) | 29.80 s | 36.56 s |
| End-to-end latency (min – max) | 22.22 s – 51.46 s | 22.38 s – 52.45 s |
| File formats observed (opaque 1K) | 10 JPEG, 2 PNG | 12 JPEG |

## Verified 1K Pixel Grids Across 4 Aspect Ratios

| Aspect ratio | `nano-banana-2.1` (1K) | `nano-banana-3` (1K) | Note |
|---|---|---|---|
| `1:1` | `1024×1024` | `1024×1024` | Identical |
| `3:4` | `896×1200` | `864×1152` | Shifted |
| `4:5` | `928×1152` | **`895×1120`** | **Odd width (895px)** on NB3 — pad/crop before `yuv420p` video encoding |
| `16:9` | `1376×768` | `1344×756` | Shifted |

## Repository Layout

- `data/round1_results.jsonl` — 6 zero-cost `400` schema checks + 9 async jobs (1K/2K poster, edit, transparent RGBA PNG, 3-layer bitmap split, 8K `10880×6120`).
- `data/round2_expanded_results.jsonl` — 24 async 1K jobs (8 T2I categories + 4 same-reference edits) with pixel dimensions, byte sizes, elapsed seconds, and output SHA-256 digests.
- `figures/` — Labeled side-by-side comparison composites.
- `scripts/verify_results.py` — Summarizes and validates both JSONL files offline.
- `scripts/run_benchmark.py` — Re-runs the 12-pair benchmark with `APIKO_API_KEY` set in the environment.

## Limitations

- All 39 requests ran through APIKO on one calendar day (`2026-12-17`); latency reflects upstream load on that day and is not an SLA.
- Google `v1beta` layered SVG (`svg_layering`) is not exposed on APIKO today (verified `400 task is not supported` in Round 1) and was not called against Google AI Studio directly in this archive.
