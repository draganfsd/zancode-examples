"""Turn audio or video transcripts into LangChain Documents, one per timestamped segment.

Uses the official langchain-apify ApifyWrapper with Zancode's Audio & Video to Text Actor.
Each segment Document keeps the source URL and start/end seconds, so answers can link
back to the exact moment in the recording.

Usage:
  export APIFY_TOKEN=...
  python audio_documents.py https://upload.wikimedia.org/wikipedia/commons/a/a1/Gettysburg_by_Britton.ogg
"""
import argparse
import os

from langchain_apify import ApifyWrapper
from langchain_core.documents import Document


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("urls", nargs="+", help="Direct audio/video file URLs (up to 20)")
    p.add_argument("--model", choices=("fast", "accurate"), default="fast")
    p.add_argument("--language", default="auto")
    a = p.parse_args()
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        p.error("Set APIFY_TOKEN in your environment.")

    # langchain-apify 0.1.4 does not pass apify_api_token on to ApifyDatasetLoader,
    # so it must also be set as APIFY_API_TOKEN (tested 2026-12-18).
    os.environ["APIFY_API_TOKEN"] = token  # same account for the run and the dataset read
    loader = ApifyWrapper(apify_api_token=token).call_actor(
        actor_id="zancode/audio-to-text",
        run_input={"urls": a.urls, "model": a.model, "language": a.language, "includeTimestamps": True},
        # Keep the whole row in metadata; segments are expanded below.
        dataset_mapping_function=lambda row: Document(page_content=row.get("text") or "", metadata={"row": row}),
        timeout_secs=3600,
    )
    segments = []
    for doc in loader.load():
        row = doc.metadata["row"]
        print(f"#{row['index']} {row['status']} language={row.get('language')} billedMinutes={row.get('billedMinutes')}")
        for s in row.get("segments") or []:
            segments.append(Document(page_content=s["text"], metadata={
                "source": row["url"], "start": s["startSeconds"], "end": s["endSeconds"], "language": row.get("language")}))
    print(f"{len(segments)} segment documents")
    for d in segments[:3]:
        print(f"  [{d.metadata['start']:.1f}-{d.metadata['end']:.1f}s] {d.page_content}")


if __name__ == "__main__":
    main()
