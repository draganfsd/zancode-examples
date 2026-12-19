"""Run bulk OCR and export rows that meet a confidence threshold."""

import argparse
import csv
import os
from pathlib import Path

from apify_client import ApifyClient




def call_actor(client, actor_id, run_input, timeout_secs):
    """Start a run and wait for it; works with apify-client 1.x/2.x (timeout_secs) and 3.x (run_timeout)."""
    import inspect
    from datetime import timedelta
    actor = client.actor(actor_id)
    if "run_timeout" in inspect.signature(actor.call).parameters:
        return actor.call(run_input=run_input, run_timeout=timedelta(seconds=timeout_secs))
    return actor.call(run_input=run_input, timeout_secs=timeout_secs)

def run_field(run, key, attr):
    """Read a run field from apify-client 1.x (dict) or 2.x+ (model)."""
    return run[key] if isinstance(run, dict) else getattr(run, attr)

def safe_cell(value):
    """Neutralise spreadsheet formulas in untrusted OCR text (=, +, -, @, tab, CR)."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", nargs="+", help="Public image URLs (up to 100)")
    parser.add_argument("--languages", default="eng", help="OCR codes joined by +, e.g. eng+deu")
    parser.add_argument("--min-confidence", type=float, default=60)
    parser.add_argument("--output", type=Path, default=Path("ocr.csv"))
    args = parser.parse_args()
    if len(args.urls) > 100:
        parser.error("Provide at most 100 image URLs.")
    if not 0 <= args.min_confidence <= 100:
        parser.error("--min-confidence must be between 0 and 100.")
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        parser.error("Set APIFY_TOKEN in your environment.")

    client = ApifyClient(token)
    actor_input = {"urls": args.urls, "languages": args.languages}
    run = call_actor(client, "zancode/image-to-text-ocr", actor_input, 600)
    status = run_field(run, "status", "status") if run else "no run"
    if str(status).split(".")[-1].upper() != "SUCCEEDED":
        raise SystemExit(f"Apify run did not succeed ({status}).")

    dataset = client.dataset(run_field(run, "defaultDatasetId", "default_dataset_id"))
    fields = ("index", "url", "status", "meanConfidence", "text")
    with args.output.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(fields)
        for row in dataset.iterate_items():
            confidence = row.get("meanConfidence")
            if confidence is not None and confidence >= args.min_confidence:
                writer.writerow([safe_cell(row.get(field)) for field in fields])


if __name__ == "__main__":
    main()
