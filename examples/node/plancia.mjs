// Minimal Plancia API client for Node 18+ (built-in fetch, no dependencies).
//   export PLANCIA_API_KEY=pl_your_key_here
//   node plancia.mjs prices
//   node plancia.mjs clip "Slow waves at sunset, golden light" 9:16
//   node plancia.mjs translate https://example.com/video.mp4 es bocca
// Docs: https://plancia.io/developers/
import { writeFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

const API = "https://plancia.io";
const auth = () => ({ Authorization: `Bearer ${process.env.PLANCIA_API_KEY}` });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function call(method, path, body, { key = true, headers = {} } = {}) {
  const res = await fetch(API + path, {
    method,
    headers: { Accept: "application/json", ...(body ? { "Content-Type": "application/json" } : {}), ...(key ? auth() : {}), ...headers },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json();
  if (!res.ok || data.ok === false) throw new Error(`Plancia error ${res.status} ${data.error?.code}: ${data.error?.message}`);
  return data;
}

async function waitFor(jobId, everyMs) {
  for (;;) {            // max 30 requests per minute per key
    const job = await call("GET", `/v1/jobs/${jobId}`);
    if (job.stato !== "in_corso") return job;
    await sleep(everyMs);
  }
}

async function download(jobId) {
  const res = await fetch(`${API}/v1/jobs/${jobId}/file.mp4`, { headers: auth() });
  if (!res.ok) throw new Error(`download failed: ${res.status}`);
  const file = `plancia-${jobId}.mp4`;
  await writeFile(file, Buffer.from(await res.arrayBuffer()));
  console.log("saved", file);
}

const [cmd, a, b, c] = process.argv.slice(2);
if (cmd === "prices") {
  console.log(JSON.stringify(await call("GET", "/v1/prezzi", null, { key: false }), null, 2));
} else if (cmd === "clip" || cmd === "translate") {
  const job = cmd === "clip"
    ? await call("POST", "/v1/clip", { prompt: a, durata: 10, formato: b || "9:16", qualita: "standard" })
    : await call("POST", "/v1/traduzioni", { video_url: a, lingua: b, modo: c || "traduci" }, { headers: { "Idempotency-Key": `ex-${randomUUID()}` } });
  console.log(`job ${job.job_id}: ${job.prezzo_eur} EUR, about ${job.attesa_stimata_secondi} s`);
  const done = await waitFor(job.job_id, cmd === "clip" ? 6000 : 10000);
  if (done.stato === "completato") await download(done.job_id);
  else throw new Error(`job ${done.stato}: ${done.errore} (the charge was refunded)`);
} else {
  console.log("usage: node plancia.mjs prices | clip \"description\" [9:16|16:9] | translate URL LANG [traduci|labiale|bocca]");
}
