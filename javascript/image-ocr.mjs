// Usage: node image-ocr.mjs <image-url> [more urls...] [--languages=eng+deu]
import { runActor } from './run-actor.mjs';

const args = process.argv.slice(2);
const languages = args.find((a) => a.startsWith('--languages='))?.slice(12) ?? 'eng';
const urls = args.filter((a) => !a.startsWith('--'));
if (!urls.length) {
  console.error('Usage: node image-ocr.mjs <image-url> [...] [--languages=eng+deu]');
  process.exit(2);
}

try {
  const { items } = await runActor('zancode/image-to-text-ocr', { urls, languages }, { maxTotalChargeUsd: 1 });
  for (const row of items) {
    const head = `#${row.index} ${row.status} confidence=${row.meanConfidence ?? 'n/a'}${row.error ? ` (${row.error})` : ''}`;
    console.log(head);
    if (row.text) console.log(row.text.trim().slice(0, 500));
  }
} catch (err) {
  console.error(err.message);
  process.exit(1);
}
