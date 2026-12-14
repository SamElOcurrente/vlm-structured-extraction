from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from pydantic import BaseModel, ValidationError

from .client import ChatBackend, build_messages


@dataclass
class ExtractionResult:
    status: str  # "ok" | "needs_review"
    data: dict | None
    errors: list[str] = field(default_factory=list)
    attempts: int = 0
    latency_ms: float = 0.0


def validate(raw: str, schema: type[BaseModel]) -> tuple[BaseModel | None, list[str]]:
    try:
        obj = schema.model_validate_json(raw)
    except ValidationError as e:
        return None, [f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()]
    rules = getattr(obj, "rules", None)
    return obj, (rules() if callable(rules) else [])


def extract(
    backend: ChatBackend,
    image_url: str,
    schema_name: str,
    schema: type[BaseModel],
    max_retries: int = 2,
) -> ExtractionResult:
    start = time.perf_counter()
    json_schema = schema.model_json_schema()
    messages = build_messages(image_url, schema_name, json_schema)
    obj, errors, raw = None, [], ""
    for attempt in range(1, max_retries + 2):
        raw = backend.complete(messages, json_schema)
        obj, errors = validate(raw, schema)
        if obj is not None and not errors:
            return ExtractionResult(
                "ok", obj.model_dump(mode="json"), [], attempt, (time.perf_counter() - start) * 1000
            )
        messages = [
            *messages,
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": "Your answer has these problems:\n- "
                + "\n- ".join(errors)
                + "\nLook at the image again and answer with corrected JSON only.",
            },
        ]
    data = obj.model_dump(mode="json") if obj is not None else _safe_json(raw)
    return ExtractionResult(
        "needs_review", data, errors, max_retries + 1, (time.perf_counter() - start) * 1000
    )


def _safe_json(raw: str) -> dict | None:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None
