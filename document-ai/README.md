# Document AI: PDF, OCR and audio/podcast transcription

Working examples for three pay-per-use [Apify](https://apify.com) Actors by Zancode that turn files into text for LLM, RAG and automation pipelines:

| Actor | What it does | Price |
|---|---|---|
| [PDF to Text for LLM & RAG](https://apify.com/zancode/pdf-to-text) | Page-by-page text from PDF URLs | $0.004 per PDF that returns text |
| [Image to Text OCR – Bulk Extraction](https://apify.com/zancode/image-to-text-ocr) | Text + 0–100 confidence from image URLs (Tesseract; eng, deu, fra, spa) | $0.0025 per image read with confidence ≥ 60 |
| [Audio & Video to Text – Whisper Transcription](https://apify.com/zancode/audio-to-text) | Transcripts, language, optional timestamps from direct media file URLs | $0.006 per started minute (Fast), $0.015 (Accurate) |

Prices are the Actors' base pay-per-event rates (lower on higher Apify plans), with no start fee. The exact billing rules (what is free, how partial results and silent audio are counted) are on each Actor's **Pricing** tab and README; check them there, since they are the source of truth. The free Apify plan includes a monthly usage credit.

Every example in this folder was run against the live Actors on 2026-12-18; see [Tested](#tested).

## Quickstart

1. Create an Apify account and copy your API token from **Console → Settings → API & Integrations**.
2. Put the token in your environment, never in code or committed files:

   ```bash
   read -rs -p 'Apify API token: ' APIFY_TOKEN && export APIFY_TOKEN
   ```
3. Pick an example (paths below are relative to this `document-ai/` folder):

| Folder | Stack | Examples |
|---|---|---|
| [`python/`](python) | `apify-client` 1.x and 3.x | PDF → RAG chunks (JSONL), bulk OCR → CSV, audio → `.txt` + segments |
| [`javascript/`](javascript) | Node 18+, `apify-client` | async run, wait, paginated dataset read, spending cap |
| [`n8n/`](n8n) | n8n HTTP Request + Code nodes | PDF → page chunks, OCR → reviewed text, audio → timestamped segments |
| [`langchain/`](langchain) | `langchain-apify`, BM25 (no LLM key needed) | PDF + OCR → Documents → retriever with page citations; audio → segment Documents |
| [`llamaindex/`](llamaindex) | `llama-index-readers-apify` | PDF → Documents → nodes |
| [`mcp/`](mcp) | official Apify MCP server | expose the three Actors as tools to Claude, Cursor, VS Code and other MCP clients |

```sh
cd python && pip install -r requirements.txt
python pdf_to_rag_chunks.py https://arxiv.org/pdf/1706.03762 --pages 1-3 --output chunks.jsonl
```

```sh
cd javascript && npm install
node audio-to-text.mjs https://upload.wikimedia.org/wikipedia/commons/a/a1/Gettysburg_by_Britton.ogg --timestamps
```

### Podcasts

The audio Actor also reads podcast feeds. Pass an RSS URL or an Apple Podcasts show link and it transcribes the newest episodes:

```sh
cd python
python transcribe.py --feed https://podcasts.apple.com/us/podcast/nasa-daily/id1757497042 --episodes 1 --output-dir nasa
```

`--feed` is repeatable (up to 5 feeds), `--episodes` sets how many of the newest episodes per feed, and `--title-contains` filters by title. Reading the feed is free; only transcribed minutes are billed. Each episode row includes `episode` (podcast, title, publish date, GUID). Transcribe only shows you have the right to use.

## Output you get

Each input URL normally becomes one dataset row with a clear `status`:

- PDF: `ok`, `partial`, `no-text` or `error` (with a code such as `encrypted`, `http-error`, `too-large`, `spending-limit`), `pages[]` with page numbers, `pagesWithoutText` (selected pages with no text layer, including blank pages).
- OCR: `ok`, `low-confidence`, `no-text` or `error`, `meanConfidence`, optional word-level text with confidence (`includeWords`).
- Audio: `ok`, `no-speech` or `error`, `language`, `durationSeconds`, `billedMinutes` (confirmed charged minutes), optional `segments[]` with start/end seconds.

Real PDF row (text shortened):

```json
{"index": 0, "url": "https://arxiv.org/pdf/1706.03762", "status": "ok", "pageCount": 15, "extractedPages": 3,
 "pagesWithoutText": [], "pages": [{"page": 1, "chars": 2898, "text": "Provided proper attribution is provided, ..."}]}
```

## Use the Actors in AI agents (MCP)

The official Apify MCP server exposes any Store Actor as a tool. Point your MCP client at:

```
https://mcp.apify.com/?actors=zancode/pdf-to-text,zancode/image-to-text-ocr,zancode/audio-to-text
```

with the header `Authorization: Bearer <APIFY_TOKEN>`. The tools appear as `zancode--pdf-to-text`, `zancode--image-to-text-ocr` and `zancode--audio-to-text`. See [`mcp/`](mcp) for client configs and a check script.

## No-code platforms

Apify's official integrations for [Make](https://docs.apify.com/platform/integrations/make), [Zapier](https://zapier.com/apps/apify/integrations), [n8n](https://docs.apify.com/platform/integrations/n8n), [Pipedream](https://pipedream.com/apps/apify), [Activepieces](https://docs.apify.com/integrations/activepieces), [Dify](https://marketplace.dify.ai/plugin/apify/apify-integration) and [Flowise](https://docs.apify.com/platform/integrations/flowise) can run these Actors: choose **Run Actor**, enter the Actor ID (for example `zancode/pdf-to-text`) and the JSON input shown in this repo. The n8n folder has ready-to-import workflows that only need the HTTP Request node.

## Limits worth knowing

- PDF reads the text layer only (no OCR). Scanned pages are listed in `pagesWithoutText`; send page images to the OCR Actor.
- OCR works best on screenshots, scans and documents up to about 3 megapixels; images above 12 megapixels are rejected and very large photos may time out.
- Audio needs direct file links (MP3, M4A, WAV, OGG, Opus, FLAC, WebM, MP4), up to 120 minutes and 500 MB each. YouTube and social media pages are not supported. Transcribe only content you have the right to use.
- The n8n examples use the synchronous `run-sync-get-dataset-items` endpoint: `?timeout=280` limits the Actor run, and the node's 300-second HTTP timeout limits the wait (Apify's synchronous endpoints wait up to 300 seconds). For long audio or big batches use the asynchronous pattern in `python/` or `javascript/`.

## Security

- Read the token from the environment (`APIFY_TOKEN`). The examples never print it.
- In n8n, after importing a workflow open **Run Zancode Actor**, create a **Header Auth** credential with name `Authorization` and value `Bearer <your token>`, and select it. The workflow files contain only a placeholder.
- Input URLs, including signed links, are stored in your own Apify run storage and in the output files. The JavaScript examples hide query strings when printing URLs. Do not pass URLs that embed secrets you cannot rotate.
- The JavaScript examples set `maxTotalChargeUsd` per run as a spending cap.

## Tested

| Example | Result (2026-12-18) |
|---|---|
| `python/*` on Python 3.14 with apify-client 1.12.2 and 3.6.1 (re-run 2026-12-19 from a fresh `pip install -r requirements.txt`) | PASS: PDF ok + http-error row skipped, OCR confidence 94, audio 2 billed minutes with 22 segments |
| `python/transcribe.py --feed <Apple Podcasts link> --episodes 1` (2026-12-19) | PASS: newest NASA Daily episode transcribed, episode title and date printed |
| `javascript/*` with apify-client 2.26.2, Node 22 | PASS, including missing-token and invalid-token errors |
| `n8n/*.json` imported and executed in n8n 3.6.8 (Docker) | PASS: 3 page chunks, 1 OCR row, 22 audio segments |
| `langchain/*` with langchain-apify 0.1.4 and 1.0.0 (2026-12-19) | PASS (langchain-community prints a sunset deprecation warning for BM25Retriever) |
| `llamaindex/pdf_reader.py` with llama-index-readers-apify 0.7.0 | PASS |
| `mcp/check_apify_mcp.py` against mcp.apify.com (mcp SDK 2.3.0) | PASS: 3 Zancode tools listed, PDF tool call succeeded |

## License

The MIT license (see `../LICENSE`) covers only the example code and workflow files in this repository. It does not cover the Zancode Actors themselves, which run on Apify under their own terms and pricing. Sample inputs are public: [arXiv 1706.03762](https://arxiv.org/abs/1706.03762) (reproduction permission stated on the paper), `testocr.png` from the [tesseract.js repository](https://github.com/naptha/tesseract.js) (Apache-2.0) and [Gettysburg_by_Britton.ogg](https://commons.wikimedia.org/wiki/File:Gettysburg_by_Britton.ogg) (public domain, Wikimedia Commons).

Zancode builds and maintains the three Actors. Questions and bug reports: the **Issues** tab on each Actor's Apify page.
