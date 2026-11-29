// Polite HTTP client: one request at a time, at least 3 s between request starts,
// timeout, bounded retries, and a log entry with a content hash for every request.
import { createHash } from "node:crypto";
import { appendFile, mkdir } from "node:fs/promises";
import path from "node:path";

const MIN_DELAY_MS = 3000;
const TIMEOUT_MS = 35000;
const RETRIES = 2;

export class PoliteClient {
  constructor({ logPath = null, delayMs = MIN_DELAY_MS, fetchImpl = fetch } = {}) {
    this.logPath = logPath;
    this.delayMs = Math.max(MIN_DELAY_MS, delayMs);
    this.fetchImpl = fetchImpl;
    this.lastStart = 0;
  }

  async #pace() {
    const wait = this.lastStart + this.delayMs - Date.now();
    if (wait > 0) await new Promise((r) => setTimeout(r, wait));
    this.lastStart = Date.now();
  }

  async #log(entry) {
    if (!this.logPath) return;
    await mkdir(path.dirname(this.logPath), { recursive: true });
    await appendFile(this.logPath, JSON.stringify(entry) + "\n");
  }

  async getText(url) {
    let lastError;
    for (let attempt = 0; attempt <= RETRIES; attempt++) {
      await this.#pace();
      const startedAt = new Date().toISOString();
      try {
        const res = await this.fetchImpl(url, {
          signal: AbortSignal.timeout(TIMEOUT_MS),
          headers: { "User-Agent": "registry-enrichment/0.1 (diploma project, low-rate)" },
        });
        const body = await res.text();
        const sha256 = createHash("sha256").update(body).digest("hex");
        await this.#log({ url, startedAt, status: res.status, bytes: body.length, sha256, attempt });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return { body, sha256, fetchedAt: startedAt, url };
      } catch (err) {
        lastError = err;
        await this.#log({ url, startedAt, error: String(err.message ?? err), attempt });
      }
    }
    throw lastError;
  }
}
