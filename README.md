> **Note:** This repository is a short, self-contained example of the kind of work I do in the
> private repositories of the companies I have worked for. It is not production code and it
> contains no proprietary code, data or models. Paths, datasets and endpoints are placeholders:
> point them to your own data before running anything.

# vlm-structured-extraction

Turn images of **receipts, invoices, forms or tables** into validated JSON with an open
vision-language model served by **vLLM**, behind a FastAPI service and a Gradio demo.

LLM output can't be trusted as it comes, so the pipeline is **guardrailed**:

1. **Constrained decoding**: the JSON Schema of the Pydantic model goes to vLLM as an
   OpenAI-style `response_format`, so the output is always parseable JSON.
2. **Schema validation**: Pydantic types, ranges and formats.
3. **Business rules**: cross-field checks (e.g. line items add up to the total, dates are not in
   the future). Each schema declares its own rules.
4. **Repair loop**: if validation fails, the errors go back to the model with the previous answer
   for a bounded number of retries.
5. **Abstention**: if it still fails, the response says so (`status: "needs_review"`) with the
   errors, instead of returning made-up data.

## Run it

```bash
cp .env.example .env              # set VLM_MODEL (any vLLM-supported VLM) and HF cache path
docker compose up -d              # vLLM (GPU) + API on :8000 + Gradio UI on :7860

curl -F "file=@/path/to/receipt.jpg" "http://localhost:8000/extract?schema=receipt"
```

Without Docker: start any OpenAI-compatible server (`vllm serve <model>`), then
`uv run vlmx-api` and `uv run --extra ui vlmx-ui`.

## Add a schema

Create a Pydantic model in `src/vlmx/schemas/`, give it a `rules()` method returning a list of
error strings, and register it in `schemas/__init__.py`. It is automatically available at
`/extract?schema=<name>` and in the UI.

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | liveness + model name |
| `GET` | `/schemas` | available schemas and their JSON Schema |
| `POST` | `/extract?schema=<name>` | multipart image → `{status, data, errors, attempts, latency_ms}` |
