"""Load PDF text into LlamaIndex Documents and nodes with Zancode's PDF to Text Actor.

Uses the official llama-index-readers-apify ApifyActor reader. Each PDF becomes one
Document (source URL, title, page count); SentenceSplitter turns it into nodes ready for
any LlamaIndex index. No LLM or embedding key is needed for this step.

Usage:
  export APIFY_TOKEN=...
  python pdf_reader.py https://arxiv.org/pdf/1706.03762 --pages 1-3
"""
import argparse
import os

from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter
from llama_index.readers.apify import ApifyActor


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("urls", nargs="+")
    p.add_argument("--pages")
    a = p.parse_args()
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        p.error("Set APIFY_TOKEN in your environment.")

    run_input = {"urls": a.urls, "includePageTexts": False}
    if a.pages:
        run_input["pages"] = a.pages
    docs = ApifyActor(token).load_data(
        actor_id="zancode/pdf-to-text",
        run_input=run_input,
        dataset_mapping_function=lambda row: Document(
            text=row.get("text") or "",
            metadata={"source": row["url"], "status": row["status"], "title": row.get("title"),
                      "pageCount": row.get("pageCount"), "error": row.get("error")},
        ),
        timeout_secs=600,
    )
    for d in docs:
        print(f"{d.metadata['status']:8} {d.metadata['source']} pages={d.metadata['pageCount']} chars={len(d.text)}")
    usable = [d for d in docs if d.metadata["status"] in ("ok", "partial")]
    nodes = SentenceSplitter(chunk_size=512, chunk_overlap=50).get_nodes_from_documents(usable)
    print(f"{len(nodes)} nodes; first node metadata: {nodes[0].metadata if nodes else None}")


if __name__ == "__main__":
    main()
