import os
#!/usr/bin/env python3
"""Expanded 12-pair (24-image) reproducible APIKO benchmark for Nano Banana 3 vs 2.1.
Total estimated cost: 12 * ($0.0169 + $0.0142) = $0.3732 (1K flat rate).
Never logs or writes API keys. Saves sanitized metadata + SHA-256 hashes to expanded_results.jsonl.
"""
import concurrent.futures
import hashlib
import json
import pathlib
import threading
import time
import urllib.error
import urllib.request
from PIL import Image

BASE = "https://api.apiko.app/v1"
KEY = os.environ["APIKO_API_KEY"]
HEADERS = {
    "Authorization": f"Bearer {KEY}",
    "Content-Type": "application/json",
    "User-Agent": "apiko-benchmark/1.0",
}

OUT_DIR = pathlib.Path("outputs/nano-banana-3-vs-nano-banana-2-1-2026-12-17/replay")
IMG_DIR = OUT_DIR / "expanded_imgs"
IMG_DIR.mkdir(parents=True, exist_ok=True)
JSONL_PATH = OUT_DIR / "expanded_results.jsonl"
LOCK = threading.Lock()

T2I_CASES = [
    ("t2i_01_en_poster_3x4", "3:4", 'Minimalist Swiss exhibition poster on matte off-white paper reading exactly "DESIGN LAB 26", subtitle "Type & Grid Systems", date "NOV 12 - 14", city "BASEL". Clean black and vermilion ink, overhead daylight.'),
    ("t2i_02_zh_signage_4x5", "4:5", 'A photograph of a wooden tea shop menu board hanging on a plaster wall. It reads exactly in Simplified Chinese: title "松风茶室", lines "白毫银针 38元", "武夷岩茶 45元", footer "每日 10:00 - 20:00". Soft natural light.'),
    ("t2i_03_ui_card_16x9", "16:9", 'Clean flat vector UI dashboard card mockup on light grey background showing a metric card titled "API LATENCY", big number "42 ms", small green badge "-12%", and three bar labels "1K", "2K", "4K". Crisp sans-serif typography.'),
    ("t2i_04_product_glass_1x1", "1:1", 'Commercial studio product photo of a clear borosilicate glass perfume bottle with a brushed brass cap and amber liquid on a pale limestone block, sharp caustics and soft side lighting, no text.'),
    ("t2i_05_diagram_16x9", "16:9", 'Clean technical isometric block diagram on warm off-white paper showing three connected modules labeled "CLIENT", "GATEWAY", and "UPSTREAM" with crisp arrows between them, minimal blue and slate ink.'),
    ("t2i_06_editorial_4x5", "4:5", 'Risograph editorial illustration on textured cream paper of a mechanical metronome next to stacked translucent blue glass plates, bold charcoal ink lines, coral and cobalt accents, no text.'),
    ("t2i_07_macro_watch_1x1", "1:1", 'Macro product photograph of a stainless steel chronograph wristwatch resting on dark slate stone, crisp dial markers, brushed lugs, subtle sapphire crystal reflection, studio lighting.'),
    ("t2i_08_arch_16x9", "16:9", 'Architectural photograph of a cantilevered concrete pavilion over a calm coastal tide pool at golden hour, warm low sunlight, crisp reflections, no text.'),
]

EDIT_CASES = [
    ("edit_01_bg_swap", "3:4", "Keep the poster and every word on it completely unchanged. Replace the surface underneath with pale terrazzo stone."),
    ("edit_02_prop_add", "4:5", "Keep the wooden tea shop menu board and every Chinese character unchanged. Add a small celadon porcelain teacup on a wooden shelf below the board."),
    ("edit_03_lighting", "1:1", "Keep the glass perfume bottle shape and brass cap identical. Change the lighting to dramatic dusk sunset light with warm long shadows across the limestone."),
    ("edit_04_material", "1:1", "Keep the wristwatch dial and hands unchanged. Change the stainless steel case and bezel to matte black titanium and replace the dark slate with warm oak wood."),
]


def api_post(path: str, payload: dict, timeout: int = 45):
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=HEADERS,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw}


def api_get(path: str, timeout: int = 30):
    req = urllib.request.Request(f"{BASE}{path}", headers=HEADERS, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def run_one(case_id: str, model: str, endpoint: str, payload: dict) -> dict:
    t0 = time.monotonic()
    body = {**payload, "model": model, "resolution": "1k", "async": True}
    http_code, submit_resp = api_post(endpoint, body)
    rec = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "case_id": case_id,
        "model": model,
        "endpoint": endpoint,
        "size": payload.get("size"),
        "submit_http": http_code,
    }
    if http_code != 200 or not submit_resp.get("id"):
        rec["status"] = "submit_error"
        rec["elapsed_s"] = round(time.monotonic() - t0, 2)
        rec["error"] = submit_resp
        return rec

    task_id = submit_resp["id"]
    rec["task_id"] = task_id
    for _ in range(72):
        time.sleep(5)
        try:
            _, p_body = api_get(f"/tasks/{task_id}")
        except Exception:
            continue
        st = p_body.get("status")
        if st in ("completed", "failed"):
            rec["status"] = st
            rec["elapsed_s"] = round(time.monotonic() - t0, 2)
            rec["fail_reason"] = p_body.get("fail_reason")
            data_items = p_body.get("data") or []
            if st == "completed" and data_items and data_items[0].get("url"):
                url = data_items[0]["url"]
                rec["signed_url_for_edit"] = url
                req = urllib.request.Request(url, headers={"User-Agent": "apiko-benchmark/1.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    raw = r.read()
                sha = hashlib.sha256(raw).hexdigest()
                fname = f"{case_id}__{model.replace('.', '_')}.bin"
                dst = IMG_DIR / fname
                dst.write_bytes(raw)
                with Image.open(dst) as im:
                    rec["format"] = im.format
                    rec["mode"] = im.mode
                    rec["width"], rec["height"] = im.size
                rec["bytes"] = len(raw)
                rec["sha256"] = sha
            return rec
    rec["status"] = "timeout"
    rec["elapsed_s"] = round(time.monotonic() - t0, 2)
    return rec


def save_rec(rec: dict):
    clean = {k: v for k, v in rec.items() if k != "signed_url_for_edit"}
    with LOCK:
        with JSONL_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(clean, ensure_ascii=False) + "\n")
        print(
            f"[{rec['case_id']}] {rec['model']} -> {rec.get('status')} "
            f"{rec.get('elapsed_s')}s {rec.get('width')}x{rec.get('height')} "
            f"{rec.get('format')} {rec.get('bytes')}B",
            flush=True,
        )


def main():
    if JSONL_PATH.exists():
        JSONL_PATH.unlink()

    # Phase 1: 8 T2I pairs (16 calls) with 4 concurrent workers
    t2i_jobs = []
    for cid, size, prompt in T2I_CASES:
        for model in ("nano-banana-3", "nano-banana-2.1"):
            t2i_jobs.append((cid, model, "/images/generations", {"prompt": prompt, "size": size}))

    ref_urls = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_one, *job) for job in t2i_jobs]
        for fut in concurrent.futures.as_completed(futs):
            rec = fut.result()
            save_rec(rec)
            if rec["model"] == "nano-banana-3" and rec.get("signed_url_for_edit"):
                ref_urls[rec["case_id"]] = rec["signed_url_for_edit"]

    # Map edit cases to their NB3 input reference URLs
    edit_ref_map = {
        "edit_01_bg_swap": ref_urls.get("t2i_01_en_poster_3x4"),
        "edit_02_prop_add": ref_urls.get("t2i_02_zh_signage_4x5"),
        "edit_03_lighting": ref_urls.get("t2i_04_product_glass_1x1"),
        "edit_04_material": ref_urls.get("t2i_07_macro_watch_1x1"),
    }

    # Phase 2: 4 Edit pairs (8 calls)
    edit_jobs = []
    for cid, size, prompt in EDIT_CASES:
        ref = edit_ref_map.get(cid)
        if not ref:
            print(f"SKIP {cid}: missing ref url", flush=True)
            continue
        for model in ("nano-banana-3", "nano-banana-2.1"):
            edit_jobs.append((cid, model, "/images/edits", {"prompt": prompt, "size": size, "images": [ref]}))

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_one, *job) for job in edit_jobs]
        for fut in concurrent.futures.as_completed(futs):
            save_rec(fut.result())

    print("EXPANDED BENCHMARK COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
