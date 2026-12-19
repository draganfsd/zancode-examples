"""Extract page-level PDF text and write JSONL for a RAG pipeline."""

import argparse
import json
import os
from pathlib import Path
import sys

from apify_client import ApifyClient

CHUNK_SIZE = 1500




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

def chunks(text):
    """Prefer a whitespace boundary in the latter half of each chunk."""
    remaining = text.strip()
    while len(remaining) > CHUNK_SIZE:
        split_at = CHUNK_SIZE
        for index in range(CHUNK_SIZE, CHUNK_SIZE // 2, -1):
            if remaining[index].isspace():
                split_at = index
                break
        yield remaining[:split_at].rstrip()
        remaining = remaining[split_at:].lstrip()
    if remaining:
        yield remaining


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", nargs="+", help="Public PDF URLs (up to 100)")
    parser.add_argument("--pages", help="Page selection, for example 1-3,7")
    parser.add_argument("--output", type=Path, default=Path("chunks.jsonl"))
    args = parser.parse_args()
    if len(args.urls) > 100:
        parser.error("Provide at most 100 PDF URLs.")
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        parser.error("Set APIFY_TOKEN in your environment.")

    client = ApifyClient(token)
    actor_input = {"urls": args.urls, "includePageTexts": True, "maxFileSizeMb": 50}
    if args.pages is not None:
        actor_input["pages"] = args.pages
    run = call_actor(client, "zancode/pdf-to-text", actor_input, 600)
    status = run_field(run, "status", "status") if run else "no run"
    if str(status).split(".")[-1].upper() != "SUCCEEDED":
        raise SystemExit(f"Apify run did not succeed ({status}).")

    dataset = client.dataset(run_field(run, "defaultDatasetId", "default_dataset_id"))
    with args.output.open("w", encoding="utf-8") as output:
        for row in dataset.iterate_items():
            if row["status"] not in ("ok", "partial"):
                code = row.get("error") or row["status"]
                print(f"Skipped input {row['index']}: {code}", file=sys.stderr)
                continue
            for page in row["pages"]:
                if not (page.get("text") or "").strip():
                    continue  # partial PDFs include selected pages without text
                for chunk in chunks(page["text"]):
                    record = {
                        "text": chunk,
                        "metadata": {"source_url": row["url"], "page": page["page"]},
                    }
                    output.write(json.dumps(record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
