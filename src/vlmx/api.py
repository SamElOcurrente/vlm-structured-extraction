from __future__ import annotations

from dataclasses import asdict

from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from .client import VLLMBackend, encode_image
from .guardrails import extract
from .schemas import SCHEMAS
from .settings import settings

app = FastAPI(title="VLM structured extraction")
_backend: VLLMBackend | None = None


def backend() -> VLLMBackend:
    global _backend
    if _backend is None:
        _backend = VLLMBackend()
    return _backend


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": settings.model}


@app.get("/schemas")
def schemas() -> dict:
    return {name: s.model_json_schema() for name, s in SCHEMAS.items()}


@app.post("/extract")
async def extract_endpoint(file: UploadFile = File(...), schema: str = Query("receipt")) -> dict:
    if schema not in SCHEMAS:
        raise HTTPException(404, f"unknown schema '{schema}', use one of {list(SCHEMAS)}")
    data = await file.read()
    try:
        image_url = encode_image(data, settings.max_image_side)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"not a valid image: {e}") from e
    result = extract(backend(), image_url, schema, SCHEMAS[schema], settings.max_retries)
    return asdict(result)


def run() -> None:
    import uvicorn

    uvicorn.run("vlmx.api:app", host="0.0.0.0", port=8000)
