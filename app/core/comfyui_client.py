"""
Massive IA - Client async pour l'API ComfyUI
Gere l'envoi de workflows, le suivi par WebSocket, et la recuperation des images.

ComfyUI expose :
  - POST /prompt        : soumettre un workflow JSON
  - GET  /history/{id}  : recuperer le resultat d'un prompt
  - GET  /view          : telecharger une image generee
  - WS   /ws?clientId=X : suivi temps reel de la progression
"""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Any

import httpx
import websockets

from app.core.config import get_settings
from app.core.logger import logger


class ComfyUIError(Exception):
    """Erreur lors de la communication avec ComfyUI."""
    pass


class ComfyUIClient:
    """Client async pour piloter ComfyUI via son API REST + WebSocket.

    Usage :
        async with ComfyUIClient() as client:
            images = await client.run_workflow(workflow_dict)
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.comfyui.base_url
        self._ws_url = f"ws://{settings.comfyui.host}:{settings.comfyui.port}/ws"
        self._timeout = settings.comfyui.timeout
        self._client_id = str(uuid.uuid4())
        self._http: httpx.AsyncClient | None = None

    async def __aenter__(self) -> ComfyUIClient:
        self._http = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=httpx.Timeout(self._timeout, connect=10.0),
        )
        return self

    async def __aexit__(self, *exc: Any) -> None:
        if self._http:
            await self._http.aclose()
            self._http = None

    # --- API publique ---

    async def health_check(self) -> bool:
        """Verifie que ComfyUI est accessible."""
        try:
            resp = await self._http.get("/system_stats")
            return resp.status_code == 200
        except (httpx.ConnectError, httpx.TimeoutException):
            return False

    async def run_workflow(
        self,
        workflow: dict[str, Any],
        progress_callback: Any | None = None,
    ) -> list[bytes]:
        """Soumet un workflow et attend les images resultantes.

        Args:
            workflow: Le workflow ComfyUI au format API (dict des nodes).
            progress_callback: Optionnel, callable(step, total) pour le suivi.

        Returns:
            Liste de bytes (images PNG generees).
        """
        prompt_id = await self._queue_prompt(workflow)
        logger.info("Workflow soumis | prompt_id={}", prompt_id)

        await self._wait_for_completion(prompt_id, progress_callback)
        logger.info("Workflow termine | prompt_id={}", prompt_id)

        images = await self._get_images(prompt_id)
        logger.info("Images recuperees | count={}", len(images))

        return images

    async def run_workflow_from_file(
        self,
        workflow_path: Path,
        overrides: dict[str, Any] | None = None,
        progress_callback: Any | None = None,
    ) -> list[bytes]:
        """Charge un workflow JSON depuis un fichier et l'execute.

        Args:
            workflow_path: Chemin vers le fichier .json du workflow.
            overrides: Dict de valeurs a injecter dans le workflow.
                       Format : {"node_id": {"param": value}}
            progress_callback: Optionnel, callable(step, total).

        Returns:
            Liste de bytes (images PNG).
        """
        if not workflow_path.exists():
            raise ComfyUIError(f"Workflow introuvable : {workflow_path}")

        with open(workflow_path, "r", encoding="utf-8") as f:
            workflow = json.load(f)

        if overrides:
            workflow = self._apply_overrides(workflow, overrides)

        return await self.run_workflow(workflow, progress_callback)

    async def upload_image(
        self,
        image_data: bytes,
        filename: str,
        subfolder: str = "",
        overwrite: bool = True,
    ) -> dict[str, str]:
        """Upload une image vers ComfyUI pour utilisation dans un workflow.

        Args:
            image_data: Contenu binaire de l'image.
            filename: Nom du fichier.
            subfolder: Sous-dossier dans le input de ComfyUI.
            overwrite: Ecraser si le fichier existe.

        Returns:
            Dict avec les infos du fichier uploade (name, subfolder, type).
        """
        files = {"image": (filename, image_data, "image/png")}
        data = {"overwrite": str(overwrite).lower()}
        if subfolder:
            data["subfolder"] = subfolder

        resp = await self._http.post("/upload/image", files=files, data=data)
        if resp.status_code != 200:
            raise ComfyUIError(f"Upload echoue : {resp.status_code} - {resp.text}")

        result = resp.json()
        logger.debug("Image uploadee vers ComfyUI | filename={}", filename)
        return result

    # --- Methodes internes ---

    async def _queue_prompt(self, workflow: dict[str, Any]) -> str:
        """Soumet le workflow a la queue de ComfyUI."""
        payload = {
            "prompt": workflow,
            "client_id": self._client_id,
        }

        resp = await self._http.post("/prompt", json=payload)
        if resp.status_code != 200:
            error_detail = resp.text
            raise ComfyUIError(
                f"Erreur ComfyUI /prompt : {resp.status_code} - {error_detail}"
            )

        data = resp.json()
        return data["prompt_id"]

    async def _wait_for_completion(
        self,
        prompt_id: str,
        progress_callback: Any | None = None,
    ) -> None:
        """Ecoute le WebSocket jusqu'a la fin de l'execution."""
        ws_url = f"{self._ws_url}?clientId={self._client_id}"

        try:
            async with websockets.connect(ws_url) as ws:
                while True:
                    raw = await asyncio.wait_for(
                        ws.recv(), timeout=self._timeout
                    )
                    message = json.loads(raw)
                    msg_type = message.get("type")

                    if msg_type == "progress":
                        data = message.get("data", {})
                        step = data.get("value", 0)
                        total = data.get("max", 0)
                        logger.debug(
                            "Progression | step={}/{}", step, total
                        )
                        if progress_callback:
                            progress_callback(step, total)

                    elif msg_type == "executing":
                        data = message.get("data", {})
                        if data.get("node") is None:
                            # Execution terminee
                            break

                    elif msg_type == "execution_error":
                        data = message.get("data", {})
                        raise ComfyUIError(
                            f"Erreur d'execution ComfyUI : {data}"
                        )

        except asyncio.TimeoutError:
            raise ComfyUIError(
                f"Timeout ComfyUI apres {self._timeout}s pour prompt {prompt_id}"
            )
        except websockets.exceptions.ConnectionClosedError as e:
            raise ComfyUIError(f"WebSocket ComfyUI ferme : {e}")

    async def _get_images(self, prompt_id: str) -> list[bytes]:
        """Recupere les images generees depuis /history."""
        resp = await self._http.get(f"/history/{prompt_id}")
        if resp.status_code != 200:
            raise ComfyUIError(f"Erreur /history : {resp.status_code}")

        history = resp.json()
        prompt_data = history.get(prompt_id, {})
        outputs = prompt_data.get("outputs", {})

        images: list[bytes] = []

        for node_id, node_output in outputs.items():
            for image_info in node_output.get("images", []):
                filename = image_info["filename"]
                subfolder = image_info.get("subfolder", "")
                img_type = image_info.get("type", "output")

                params = {
                    "filename": filename,
                    "subfolder": subfolder,
                    "type": img_type,
                }
                img_resp = await self._http.get("/view", params=params)
                if img_resp.status_code == 200:
                    images.append(img_resp.content)
                else:
                    logger.warning(
                        "Image non recuperee | filename={} | status={}",
                        filename,
                        img_resp.status_code,
                    )

        return images

    @staticmethod
    def _apply_overrides(
        workflow: dict[str, Any],
        overrides: dict[str, Any],
    ) -> dict[str, Any]:
        """Injecte des valeurs dans les nodes du workflow.

        overrides format :
            {"node_id": {"inputs": {"param_name": value}}}
        ou simplifie :
            {"node_id": {"param_name": value}}
        """
        for node_id, params in overrides.items():
            if node_id not in workflow:
                logger.warning("Node {} introuvable dans le workflow", node_id)
                continue

            node = workflow[node_id]
            if "inputs" in params:
                node.setdefault("inputs", {}).update(params["inputs"])
            else:
                # Format simplifie - on merge directement dans inputs
                node.setdefault("inputs", {}).update(params)

        return workflow
