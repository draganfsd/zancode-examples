# Zancode Examples

Tested, copy-paste integration examples for [Zancode](https://apify.com/zancode) products. Each folder covers one product family with working code for common stacks (Python, JavaScript, n8n, LangChain, LlamaIndex, MCP) and a record of when and how it was tested against the live service.

## Products

| Folder | Products | Platform |
|---|---|---|
| [`document-ai/`](document-ai) | [PDF to Text for LLM & RAG](https://apify.com/zancode/pdf-to-text), [Image to Text OCR – Bulk Extraction](https://apify.com/zancode/image-to-text-ocr), [Audio & Video to Text – Whisper Transcription](https://apify.com/zancode/audio-to-text) (files and podcast feeds) | Apify |

New product families get their own top-level folder with the same layout.

## Conventions

- **Secrets stay out of code.** Every example reads its API token from the environment (`APIFY_TOKEN` for Apify products) and never prints it.
- **Tested means run live.** Each folder's README has a *Tested* table with the date, library versions and result. Mock tests are not listed as live tests.
- **Prices are the products' published rates.** The product page is the source of truth for pricing and billing rules.
- **Examples only.** The code here shows how to call the products. The products themselves are separate services with their own terms.

## License

MIT for the example code and workflow files in this repository (see [`LICENSE`](LICENSE)). It does not cover the Zancode products.

Questions and bug reports: the **Issues** tab of this repository or of the product page.
