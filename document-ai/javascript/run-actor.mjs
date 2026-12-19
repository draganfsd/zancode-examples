// Shared helper: start an Actor run, wait for it, and read every dataset row.
// The token is read from the APIFY_TOKEN environment variable and never printed.
import { ApifyClient } from 'apify-client';

/** Hide query strings (signed-link secrets) when printing URLs. */
export function redact(url) {
  try {
    const u = new URL(url);
    return u.search ? `${u.origin}${u.pathname}?…` : url;
  } catch {
    return '<invalid url>';
  }
}

export function getClient() {
  const token = process.env.APIFY_TOKEN;
  if (!token) {
    console.error('Set APIFY_TOKEN in your environment.');
    process.exit(2);
  }
  return new ApifyClient({ token });
}

/**
 * Run an Actor asynchronously and return its dataset items.
 * @param {string} actorId e.g. "zancode/pdf-to-text"
 * @param {object} input Actor input
 * @param {{timeoutSecs?: number, waitSecs?: number, maxTotalChargeUsd?: number}} options
 */
export async function runActor(actorId, input, { timeoutSecs = 600, waitSecs = 900, maxTotalChargeUsd } = {}) {
  const client = getClient();
  const startOptions = { timeout: timeoutSecs };
  if (maxTotalChargeUsd !== undefined) startOptions.maxTotalChargeUsd = maxTotalChargeUsd;

  const run = await client.actor(actorId).start(input, startOptions);
  console.error(`Started run ${run.id}; waiting up to ${waitSecs} s.`);
  const finished = await client.run(run.id).waitForFinish({ waitSecs });

  if (finished.status === 'RUNNING' || finished.status === 'READY') {
    throw new Error(`Run ${run.id} is still ${finished.status} after ${waitSecs} s. Check it later in Apify Console.`);
  }
  if (finished.status !== 'SUCCEEDED') {
    throw new Error(`Run ${run.id} finished with status ${finished.status}.`);
  }

  // Page through the dataset so large runs are read completely.
  const dataset = client.dataset(finished.defaultDatasetId);
  const items = [];
  const limit = 1000;
  for (let offset = 0; ; offset += limit) {
    const page = await dataset.listItems({ offset, limit });
    items.push(...page.items);
    if (page.items.length < limit) break;
  }
  if (input?.urls && items.length < input.urls.length) {
    console.error(`Run ${run.id}: ${items.length} of ${input.urls.length} rows in the dataset; open the run in Apify Console to check the rest.`);
  }
  return { run: finished, items };
}
