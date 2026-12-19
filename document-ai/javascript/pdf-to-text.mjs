// Usage: node pdf-to-text.mjs <pdf-url> [more urls...] [--pages=1-3]
// Prints one line per PDF with its status and writes page-level chunks to chunks.jsonl.
import { writeFileSync } from 'node:fs';
import { redact, runActor } from './run-actor.mjs';

const args = process.argv.slice(2);
const pages = args.find((a) => a.startsWith('--pages='))?.slice(8);
const urls = args.filter((a) => !a.startsWith('--'));
if (!urls.length) {
  console.error('Usage: node pdf-to-text.mjs <pdf-url> [...] [--pages=1-3]');
  process.exit(2);
}

const input = { urls, includePageTexts: true };
if (pages) input.pages = pages;

try {
  const { items } = await runActor('zancode/pdf-to-text', input, { maxTotalChargeUsd: 1 });
  const lines = [];
  for (const row of items) {
    console.log(`#${row.index} ${row.status}${row.error ? ` (${row.error})` : ''} ${redact(row.url)}`);
    if (row.status !== 'ok' && row.status !== 'partial') continue;
    for (const page of row.pages ?? []) {
      if (!page.text?.trim()) continue; // partial PDFs include selected pages without text
      lines.push(JSON.stringify({ text: page.text, metadata: { source: row.url, page: page.page, title: row.title } }));
    }
  }
  writeFileSync('chunks.jsonl', lines.join('\n') + (lines.length ? '\n' : ''));
  console.log(`Wrote ${lines.length} page chunks to chunks.jsonl`);
} catch (err) {
  console.error(err.message);
  process.exit(1);
}
