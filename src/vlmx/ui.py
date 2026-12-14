from __future__ import annotations

import io
import json
import os

import gradio as gr
import httpx

from .schemas import SCHEMAS

API_URL = os.environ.get("API_URL", "http://localhost:8000")


def call_api(image, schema: str):
    if image is None:
        return "upload an image first", ""
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    r = httpx.post(
        f"{API_URL}/extract",
        params={"schema": schema},
        files={"file": ("image.png", buf.getvalue(), "image/png")},
        timeout=300,
    )
    r.raise_for_status()
    res = r.json()
    summary = f"**{res['status']}** · {res['attempts']} attempt(s) · {res['latency_ms']:.0f} ms"
    if res["errors"]:
        summary += "\n\n" + "\n".join(f"- {e}" for e in res["errors"])
    return summary, json.dumps(res["data"], indent=2, ensure_ascii=False)


def run() -> None:
    with gr.Blocks(title="VLM structured extraction") as demo:
        gr.Markdown("# Structured extraction from images")
        with gr.Row():
            with gr.Column():
                image = gr.Image(type="pil")
                schema = gr.Dropdown(list(SCHEMAS), value="receipt", label="schema")
                btn = gr.Button("Extract", variant="primary")
            with gr.Column():
                status = gr.Markdown()
                output = gr.Code(language="json")
        btn.click(call_api, [image, schema], [status, output])
    demo.launch(server_name="0.0.0.0", server_port=7860)
