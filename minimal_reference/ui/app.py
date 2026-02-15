from __future__ import annotations

import os

import requests
from nicegui import ui

API_URL = os.getenv("MINIMAL_API_URL", "http://127.0.0.1:9000")
history: list[dict[str, str]] = []


async def send_message() -> None:
    prompt = message_input.value.strip()
    if not prompt:
        return

    message_input.value = ""
    with chat_box:
        with ui.chat_message(name="You", sent=True):
            ui.markdown(prompt)

    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={"message": prompt, "history": history},
            timeout=40,
        )
        response.raise_for_status()
        answer = response.json().get("answer", "No response")
    except Exception as exc:
        answer = f"Error: {exc}"

    history.append({"role": "user", "content": prompt})
    history.append({"role": "assistant", "content": answer})

    with chat_box:
        with ui.chat_message(name="Assistant"):
            ui.markdown(answer)


with ui.column().classes("w-full max-w-3xl mx-auto p-4 gap-3"):
    ui.label("Minimal MCP + LLM UI").classes("text-2xl font-bold")
    ui.label("Talk to `/chat` from the minimal API.").classes("text-gray-600")

    chat_box = ui.column().classes("w-full border rounded p-3 gap-2")
    chat_box.style("min-height: 58vh; max-height: 64vh; overflow-y: auto;")

    with ui.row().classes("w-full gap-2"):
        message_input = ui.input(placeholder="Ask anything...").classes("flex-1")
        ui.button("Send", on_click=send_message)

message_input.on("keydown.enter", send_message)

ui.run(title="Minimal MCP UI", port=9002)
