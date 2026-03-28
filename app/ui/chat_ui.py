"""
Massive IA - Onglet Chat (Ollama / Mistral)
Interface conversationnelle connectee a Ollama en local (CPU-only).
"""

from __future__ import annotations

import httpx
import json
import gradio as gr

from app.core.config import get_settings
from app.core.logger import logger


def _chat_respond(
    message: str,
    history: list[dict],
    model: str,
    temperature: float,
    max_tokens: int,
    system_prompt: str,
) -> str:
    """Envoie un message a Ollama et retourne la reponse en streaming."""
    settings = get_settings()
    ollama_url = f"http://{settings.ollama.host}:{settings.ollama.port}"

    # Construire l'historique au format Ollama
    messages = []
    if system_prompt.strip():
        messages.append({"role": "system", "content": system_prompt.strip()})

    for entry in history:
        messages.append(entry)

    messages.append({"role": "user", "content": message})

    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        },
    }

    # Streaming synchrone via httpx
    partial = ""
    try:
        with httpx.Client(timeout=120.0) as client:
            with client.stream("POST", f"{ollama_url}/api/chat", json=payload) as resp:
                for line in resp.iter_lines():
                    if line.strip():
                        chunk = json.loads(line)
                        token = chunk.get("message", {}).get("content", "")
                        if token:
                            partial += token
                            yield partial
                        if chunk.get("done", False):
                            # Log les stats de generation
                            duration = chunk.get("total_duration", 0) / 1e9
                            eval_count = chunk.get("eval_count", 0)
                            speed = eval_count / duration if duration > 0 else 0
                            logger.info(
                                "Chat | tokens={} | {:.1f}s | {:.1f} tok/s",
                                eval_count, duration, speed,
                            )
                            break
    except httpx.ConnectError:
        yield (
            "Ollama n'est pas accessible. "
            "Verifie qu'il tourne avec `ollama serve` "
            f"sur {ollama_url}"
        )
    except Exception as e:
        logger.exception("Erreur chat Ollama")
        yield f"Erreur : {e}"


def create_chat_tab() -> None:
    """Cree le contenu de l'onglet Chat (a appeler dans un gr.Tab)."""
    settings = get_settings()

    gr.Markdown(
        "### Massive IA - Chat\n"
        "Agent conversationnel local (Mistral 7B sur CPU, VRAM libre pour ComfyUI)."
    )

    with gr.Row():
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(
                label="Conversation",
                height=500,
                type="messages",
                show_copy_button=True,
            )
            msg_input = gr.Textbox(
                label="Message",
                placeholder="Ecris ton message ici...",
                lines=2,
                show_label=False,
            )
            with gr.Row():
                send_btn = gr.Button("Envoyer", variant="primary")
                clear_btn = gr.Button("Nouvelle conversation")

        with gr.Column(scale=1):
            gr.Markdown("#### Parametres")
            model_select = gr.Dropdown(
                label="Modele",
                choices=[
                    "mistral:7b-instruct-q4_K_M",
                    "mistral:instruct",
                    "mistral:latest",
                ],
                value=settings.ollama.model,
            )
            temperature = gr.Slider(
                label="Temperature",
                minimum=0.0,
                maximum=2.0,
                value=0.7,
                step=0.1,
            )
            max_tokens = gr.Slider(
                label="Max tokens",
                minimum=64,
                maximum=4096,
                value=1024,
                step=64,
            )
            system_prompt = gr.Textbox(
                label="System prompt",
                placeholder="Instructions pour le modele...",
                lines=4,
                value="Tu es un assistant utile. Reponds en francais.",
            )

    # --- Logique d'interaction ---

    def user_submit(message, history):
        """Ajoute le message user a l'historique."""
        if not message.strip():
            return "", history
        history = history + [{"role": "user", "content": message}]
        return "", history

    def bot_respond(history, model, temperature, max_tokens, system_prompt):
        """Genere la reponse du bot en streaming."""
        if not history:
            yield history
            return

        last_msg = history[-1]["content"]
        # Historique sans le dernier message (qui est le user actuel)
        past = history[:-1]

        history = history + [{"role": "assistant", "content": ""}]

        for partial in _chat_respond(
            last_msg, past, model, temperature, max_tokens, system_prompt
        ):
            history[-1]["content"] = partial
            yield history

    # Envoyer avec bouton ou Enter
    msg_input.submit(
        fn=user_submit,
        inputs=[msg_input, chatbot],
        outputs=[msg_input, chatbot],
    ).then(
        fn=bot_respond,
        inputs=[chatbot, model_select, temperature, max_tokens, system_prompt],
        outputs=[chatbot],
    )

    send_btn.click(
        fn=user_submit,
        inputs=[msg_input, chatbot],
        outputs=[msg_input, chatbot],
    ).then(
        fn=bot_respond,
        inputs=[chatbot, model_select, temperature, max_tokens, system_prompt],
        outputs=[chatbot],
    )

    clear_btn.click(fn=lambda: [], outputs=[chatbot])
