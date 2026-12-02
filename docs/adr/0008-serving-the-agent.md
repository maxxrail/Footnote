# 0008. Serving the agent: one small container, ONNX embeddings, keys + spend cap, replayed browser test

- Status: accepted
- Date: 2026-12-02
- Part: 6

## Context

Part 6 puts the agent behind a public URL that someone can open from a link. Four constraints:
- **Memory.** The cheapest always-on host is a 512 MB instance (Render `starter`, $7/month).
  The query embedder is BGE-small, and sentence-transformers pulls in torch: about 1 GB to
  install and more than 400 MB resident.
- **Cost.** Every question calls a paid model, so a leaked link must not run up a bill.
- **A fresh clone must work.** `docker compose up` has to give a working app without the 918 MB
  SEC cache or a 30-minute embedding run.
- **CI can't spend money,** but the spec wants a browser test that asks a question and opens a
  citation.

## Options

1. **Embeddings:**
   - (a) sentence-transformers + torch in the image: simplest, but heavy, and about 410 MB
     after one question;
   - (b) a hosted embedding API: small, but it costs per query, needs another key, and the
     stored chunk vectors would have to be redone;
   - (c) the model's own ONNX export on onnxruntime: no torch, same model.
2. **Access:**
   - (a) open, with only a spend cap;
   - (b) API keys plus per-key limits plus a daily spend cap;
   - (c) user accounts.
3. **Browser test in CI:**
   - (a) against a mocked API;
   - (b) against the real image with a fake LLM;
   - (c) against the real image replaying the recorded smoke-eval model responses.

## Decision

- **1(c): ONNX.** `OnnxEmbedder` runs BAAI's `onnx/model.onnx` at a pinned revision, with CLS
  pooling and an L2 norm, as sentence-transformers does for BGE.
  - On 200 real chunks the vectors differ from sentence-transformers by at most 2.4e-7
    (minimum cosine 0.99999986); 3 queries differ by at most 1.2e-7. Both carry the same model
    name, so the full corpus, embedded with torch, is searched by the image as-is.
  - Faster on this laptop's CPU: 38 s vs 55 s for 200 chunks.
  - Container memory: 140 MB idle and 312 MB after a question, with onnxruntime's CPU memory
    arena off (410 MB with it on).
  - The image is 1.5 GB and has no torch.
- **Fast first start.** The 1,022 seed chunks ship with pre-computed BGE vectors
  (`seed_corpus/bge_vectors.npz`, 0.78 MB, float16 to stay under the repo's 1 MB file limit).
  - float16 changes a vector by at most 1.2e-4; on 10 test queries the top 10 results were
    identical to float32, 10 of 10 times.
  - A fresh `docker compose up` migrates and seeds in about 4 seconds. A test fails if any
    seed chunk lacks a vector.
- **2(b): keys, limits and a spend cap.**
  - Keys come from `API_KEYS` and are compared in constant time. Only a 12-character sha256
    prefix is logged or stored. The UI takes a key from `?key=` once, so a shareable link
    works.
  - Limits: 60 requests a minute and 20–30 model calls an hour, per key. Render's
    blueprint generates one key, so every visitor with the link shares these limits and
    sees the same history.
  - The daily $ cap is summed from the stored ask and workflow runs, so it survives restarts.
  - Accounts would be more work for a demo with a handful of users.
- **3(c): replay.** CI builds the real image, loads the seed corpus with the hash embedder
  (the corpus the smoke recording was made on), and starts it with `LLM_MODE=replay`. The
  Playwright test asks a recorded qualitative question, and must get an answer with citations
  and a verified, highlighted filing passage.
  - This exercises the image, migrations, SSE, the UI and the citation resolver.
  - It costs nothing and needs no secret.
  - The same test ran against the live model locally: on the full corpus (passed, 1.1 min) and
    on a fresh-clone `docker compose up` (passed, 12 s, $0.04).

## Consequences

- **One process.** Rate limits are in memory, per process. A second instance would double
  them; they would need to move to Postgres or Redis.
- **The spend cap is checked before a run, not during one.** It can overshoot by the cost of
  the questions and workflows already in flight when it is reached: cents each, at most 4
  running at once (the worker pool).
  - Every model call is counted, even if the run then fails or the client leaves. A call to
    a model with no price counts at the highest known prices.
  - The server won't start in `anthropic` mode with an unpriced `ANTHROPIC_MODEL`.
  - A client that disconnects stops its run at the next model or tool call (part-reviewer
    findings 1 and 2).
- **Replay mode answers only the 20 recorded questions, and only on the corpus they were
  recorded on.** That is the 4-company seed with the hash embedder; the server refuses to
  start on any other, because a recorded `[^n]` would point at a different passage. It is a
  CI mode, not a product or demo mode.
- **Embedder changes need two updates.** A new embedding model means re-embedding the corpus
  and rebuilding `bge_vectors.npz` (`scripts/build_seed_vectors.py`). The ONNX revision is
  pinned in `analyst.retrieval.embed.DEFAULT_REVISION`.
- **Revisit when:**
  - there is more than one instance (shared limits);
  - users need their own history (accounts);
  - Render's 512 MB proves tight with a tearsheet (matplotlib) running next to a question.
    Then move to `standard` (2 GB, $25/month).
