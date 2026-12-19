// Usage: node audio-to-text.mjs <direct-audio-or-video-url> [...] [--model=fast|accurate] [--language=auto] [--timestamps] [--wait=3600]
import { runActor } from './run-actor.mjs';

const args = process.argv.slice(2);
const opt = (name, def) => args.find((a) => a.startsWith(`--${name}=`))?.split('=')[1] ?? def;
const urls = args.filter((a) => !a.startsWith('--'));
if (!urls.length) {
  console.error('Usage: node audio-to-text.mjs <file-url> [...] [--model=fast] [--language=auto] [--timestamps]');
  process.exit(2);
}

const input = {
  urls,
  model: opt('model', 'fast'),
  language: opt('language', 'auto'),
  includeTimestamps: args.includes('--timestamps'),
};

try {
  // Long batches: raise --wait (seconds). The run keeps going on Apify if this script stops waiting.
  const waitSecs = Number(opt('wait', 3600));
  const { items } = await runActor('zancode/audio-to-text', input, { timeoutSecs: waitSecs, waitSecs, maxTotalChargeUsd: 2 });
  for (const row of items) {
    console.log(`#${row.index} ${row.status} language=${row.language} billedMinutes=${row.billedMinutes}${row.error ? ` (${row.error})` : ''}`);
    if (row.text) console.log(row.text.slice(0, 500));
    for (const s of (row.segments ?? []).slice(0, 3)) console.log(`  [${s.startSeconds}-${s.endSeconds}] ${s.text}`);
  }
} catch (err) {
  console.error(err.message);
  process.exit(1);
}
