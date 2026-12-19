"""Transcribe direct media URLs with optional timestamped segments."""

import argparse
import json
import os
from pathlib import Path
import sys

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

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", nargs="*", help="Direct audio or video file URLs (up to 20)")
    parser.add_argument("--feed", action="append", default=[],
                        help="Podcast RSS feed URL or Apple Podcasts show link (repeatable, up to 5)")
    parser.add_argument("--episodes", type=int, default=3, help="Newest episodes per feed (default 3)")
    parser.add_argument("--title-contains", help="Only episodes whose title contains this text")
    parser.add_argument("--model", choices=("fast", "accurate"), default="fast")
    parser.add_argument("--language", default="auto", help="Whisper language code or auto")
    parser.add_argument("--timestamps", action="store_true", help="Also save segments as JSON")
    parser.add_argument("--output-dir", type=Path, default=Path("transcripts"))
    args = parser.parse_args()
    if len(args.urls) > 20:
        parser.error("Provide at most 20 media URLs.")
    if not args.urls and not args.feed:
        parser.error("Give at least one media URL or --feed.")
    if len(args.feed) > 5:
        parser.error("Provide at most 5 --feed values.")
    if not 1 <= args.episodes <= 20:
        parser.error("--episodes must be between 1 and 20.")
    if args.title_contains is not None and len(args.title_contains) > 100:
        parser.error("--title-contains must be at most 100 characters.")
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        parser.error("Set APIFY_TOKEN in your environment.")
    if args.output_dir.exists():
        parser.error("--output-dir already exists. Choose a new directory for this run.")

    client = ApifyClient(token)
    actor_input = {
        "urls": args.urls,
        "model": args.model,
        "language": args.language,
        "includeTimestamps": args.timestamps,
    }
    if args.feed:
        actor_input.update({"podcastFeeds": args.feed, "episodesPerFeed": args.episodes})
        if args.title_contains:
            actor_input["episodeTitleContains"] = args.title_contains
    run = call_actor(client, "zancode/audio-to-text", actor_input, 3600)
    status = run_field(run, "status", "status") if run else "no run"
    if str(status).split(".")[-1].upper() != "SUCCEEDED":
        raise SystemExit(f"Apify run did not succeed ({status}).")

    dataset = client.dataset(run_field(run, "defaultDatasetId", "default_dataset_id"))
    args.output_dir.mkdir(parents=True)
    for row in dataset.iterate_items():
        if row["status"] != "ok":
            code = row.get("error") or row["status"]
            minutes = row.get("billedMinutes", 0)
            print(f"Skipped input {row['index']}: {code} (billed minutes: {minutes})", file=sys.stderr)
            continue
        stem = f"transcript-{row['index']:02d}"
        (args.output_dir / f"{stem}.txt").write_text(row["text"], encoding="utf-8")
        episode = row.get("episode")
        if episode:
            print(f"#{row['index']} {episode.get('podcast')}: {episode.get('title')} ({episode.get('publishedAt')})")
        if args.timestamps:
            segments = json.dumps(row["segments"], ensure_ascii=False, indent=2)
            (args.output_dir / f"{stem}.segments.json").write_text(
                segments + "\n", encoding="utf-8"
            )


if __name__ == "__main__":
    main()
