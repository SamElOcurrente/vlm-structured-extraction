from __future__ import annotations

import base64
import io
import json
from typing import Protocol

from openai import OpenAI
from PIL import Image

from .settings import settings


def encode_image(data: bytes, max_side: int) -> str:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


class ChatBackend(Protocol):
    def complete(self, messages: list[dict], json_schema: dict) -> str: ...


class VLLMBackend:
    """OpenAI-compatible client; the JSON Schema is enforced by constrained decoding."""

    def __init__(self):
        self.client = OpenAI(
            base_url=settings.base_url,
            api_key=settings.api_key or "EMPTY",
            timeout=settings.timeout_s,
        )

    def complete(self, messages: list[dict], json_schema: dict) -> str:
        resp = self.client.chat.completions.create(
            model=settings.model,
            messages=messages,
            temperature=settings.temperature,
            max_tokens=4096,
            # OpenAI-style structured output; vLLM enforces it with guided decoding
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "extraction", "schema": json_schema},
            },
        )
        return resp.choices[0].message.content or ""


SYSTEM_PROMPT = (
    "You extract structured data from images. Answer only with JSON that follows the given "
    "schema. Copy values exactly as printed. If a field is not visible, use null; never guess."
)


def build_messages(image_url: str, schema_name: str, json_schema: dict) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": image_url}},
                {
                    "type": "text",
                    "text": f"Extract a `{schema_name}` with this JSON Schema:\n"
                    f"{json.dumps(json_schema)}",
                },
            ],
        },
    ]
