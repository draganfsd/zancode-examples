"""Build a small RAG retriever from PDFs and images with Zancode Apify Actors and LangChain.

PDF pages become one LangChain Document each (source URL + page number, for citations).
Images go through the official langchain-apify ApifyWrapper. Retrieval uses BM25,
so no LLM or embedding API key is needed. Plug the documents into any vector store instead.

Usage:
  export APIFY_TOKEN=...   # never hard-code the token
  python pdf_ocr_rag.py --pdf https://arxiv.org/pdf/1706.03762 --pages 1-3 \
      --image https://raw.githubusercontent.com/naptha/tesseract.js/master/tests/assets/images/testocr.png \
      --query "multi-head attention"
"""
import argparse
import os
import sys

from apify_client import ApifyClient
from langchain_apify import ApifyWrapper
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document




def make_wrapper(token):
    """langchain-apify >= 1.0 takes apify_token; 0.1.x takes apify_api_token."""
    import inspect
    if "apify_token" in inspect.signature(ApifyWrapper.__init__).parameters:
        return ApifyWrapper(apify_token=token)
    return ApifyWrapper(apify_api_token=token)

def call_actor(client, actor_id, run_input, timeout_secs):
    """Start a run and wait for it; works with apify-client 1.x/2.x (timeout_secs) and 3.x (run_timeout)."""
    import inspect
    from datetime import timedelta
    actor = client.actor(actor_id)
    if "run_timeout" in inspect.signature(actor.call).parameters:
        return actor.call(run_input=run_input, run_timeout=timedelta(seconds=timeout_secs))
    return actor.call(run_input=run_input, timeout_secs=timeout_secs)

def run_field(run, key, attr):
    return run[key] if isinstance(run, dict) else getattr(run, attr)


def pdf_page_documents(client, urls, pages=None):
    """One Document per PDF page; rows that are not ok/partial are reported and skipped."""
    run_input = {"urls": urls, "includePageTexts": True}
    if pages:
        run_input["pages"] = pages
    run = call_actor(client, "zancode/pdf-to-text", run_input, 600)
    status = str(run_field(run, "status", "status")).split(".")[-1].upper()
    if status != "SUCCEEDED":
        raise SystemExit(f"PDF run finished with status {status}")
    docs = []
    for row in client.dataset(run_field(run, "defaultDatasetId", "default_dataset_id")).iterate_items():
        if row["status"] not in ("ok", "partial"):
            print(f"skip PDF #{row['index']}: {row.get('error') or row['status']}", file=sys.stderr)
            continue
        for page in row.get("pages") or []:
            if not (page.get("text") or "").strip():
                continue  # partial PDFs include selected pages without text
            docs.append(Document(page_content=page["text"],
                                 metadata={"source": row["url"], "page": page["page"], "type": "pdf"}))
    return docs


def image_documents(token, urls, languages="eng"):
    """One Document per image via the official ApifyWrapper; low-confidence rows keep their status."""
    # langchain-apify 0.1.x does not pass the token on to ApifyDatasetLoader (fixed in 1.0),
    # so it is also set as APIFY_API_TOKEN for older versions.
    os.environ["APIFY_API_TOKEN"] = token  # same account for the run and the dataset read
    wrapper = make_wrapper(token)
    loader = wrapper.call_actor(
        actor_id="zancode/image-to-text-ocr",
        run_input={"urls": urls, "languages": languages},
        dataset_mapping_function=lambda row: Document(
            page_content=row.get("text") or "",
            metadata={"source": row["url"], "type": "image", "status": row["status"],
                      "confidence": row.get("meanConfidence")},
        ),
        timeout_secs=600,
    )
    return [d for d in loader.load() if d.metadata["status"] == "ok" and d.page_content.strip()]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pdf", action="append", default=[], help="PDF URL (repeatable)")
    p.add_argument("--pages", help="Page selection for PDFs, e.g. 1-3")
    p.add_argument("--image", action="append", default=[], help="Image URL (repeatable)")
    p.add_argument("--query", required=True)
    p.add_argument("-k", type=int, default=3)
    a = p.parse_args()
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        p.error("Set APIFY_TOKEN in your environment.")
    if not a.pdf and not a.image:
        p.error("Give at least one --pdf or --image URL.")

    docs = []
    if a.pdf:
        docs += pdf_page_documents(ApifyClient(token), a.pdf, a.pages)
    if a.image:
        docs += image_documents(token, a.image)
    if not docs:
        raise SystemExit("No text was extracted.")
    print(f"Loaded {len(docs)} documents.")

    retriever = BM25Retriever.from_documents(docs, k=a.k)
    for i, d in enumerate(retriever.invoke(a.query), 1):
        where = f"page {d.metadata['page']}" if d.metadata["type"] == "pdf" else f"confidence {d.metadata['confidence']}"
        print(f"\n[{i}] {d.metadata['source']} ({where})\n{d.page_content[:300].strip()}")


if __name__ == "__main__":
    main()
