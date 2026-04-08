# Massive IA - Instructions Claude Code (PC Windows)

## Qui suis-je

Tu travailles pour **Massive Medias** (massivemedias.com), une agence creative. L'utilisateur est le developpeur principal. Ce projet tourne sur un **PC Windows avec GPU NVIDIA** (RTX 3080 ou similaire). Le Mac synchronise via git.

## Le projet en 30 secondes

**Massive IA** est un serveur local Python qui expose :
- Une **API REST** (FastAPI, port 8000) consommee par le site massivemedias.com
- Un **dashboard Gradio** (monte sur FastAPI a `/dashboard`) pour tests locaux
- Le tout connecte a **ComfyUI** (port 8188, GPU) et **Ollama** (port 11434, CPU-only)
- Accessible a distance via **Cloudflare Tunnel** (api.massivemedias.com / lens.massivemedias.com)

## Architecture et ports

```
[Site massivemedias.com] --HTTPS--> [Cloudflare Tunnel] --localhost-->
                                                                      |
  [FastAPI :8000] ---- API REST (/api/v1/*)
       |                Dashboard Gradio (/dashboard)
       |                Health check (/health)
       |
       |--- [ComfyUI :8188] -- GPU -- SDXL, ControlNet, SAM
       |--- [Ollama :11434]  -- CPU -- Mistral 7B (chat)
```

**Regle VRAM critique** : Ollama tourne en CPU-only (`OLLAMA_NUM_GPU=0`) pour laisser 100% de la VRAM a ComfyUI/SDXL.

## Structure du repo

```
massive-ia/
  app/
    main.py                 # Point d'entree - FastAPI + Gradio + lifespan
    core/
      config.py             # Settings centralisees (YAML + .env + Pydantic)
      comfyui_client.py     # Client async ComfyUI (REST + WebSocket)
      logger.py             # Loguru setup
    api/
      routes.py             # POST /stickers/process, /prints/mockup, /chat, /chat/stream
      models.py             # Schemas Pydantic (request/response)
    modules/
      stickers/
        contour.py          # Detection contour alpha (OpenCV)
        stroke.py           # Fond perdu / bleed (dilatation alpha)
        shader.py           # Effets holographic / glossy
      realestate/
        hdr_pipeline.py     # Fusion HDR (Mertens)
        perspective.py      # Correction perspective
        white_balance.py    # Balance des blancs
        window_pull.py      # Window Pull via SAM
        sky_replacement.py  # Remplacement ciel via SDXL
        export.py           # Export Centris (3500px, JPEG <9Mo)
      prints/
        mockup_generator.py # Mockup via ControlNet + SDXL (ComfyUI)
    ui/
      gradio_app.py         # Dashboard multi-onglets
      chat_ui.py            # Onglet Chat (Ollama streaming)
      stickers_ui.py        # Onglet Stickers
      prints_ui.py          # Onglet Prints/Mockup
      theme.py              # Theme Gradio custom
  config/
    settings.yaml           # Config par defaut (ports, params modules)
    cloudflared.yml         # Config tunnel Cloudflare
  comfyui/
    workflows/              # Workflows ComfyUI JSON (sam_segment, controlnet_mockup, sky_inpaint)
    models/                 # Modeles IA (gitignore, a telecharger manuellement)
  scripts/
    install.bat             # Installation complete (venv, PyTorch CUDA, deps)
    start.bat               # Lance Ollama + ComfyUI + FastAPI
    start_all.bat           # Version simplifiee tout-en-un
    tunnel.bat              # Cloudflare Tunnel
    setup_ollama.bat        # Setup Ollama + pull Mistral
    create_shortcut.ps1     # Raccourci bureau
  data/                     # Uploads, outputs, temp (gitignore)
  tests/                    # Tests pytest
  .env                      # Secrets locaux (PAS dans git)
  .env.example              # Template .env
  requirements.txt          # Deps Python (PyTorch installe a part)
```

## Configuration

La config suit cette priorite : **Variables d'env > .env > settings.yaml > defauts Pydantic**

Fichier `.env` important :
```
API_SECRET_KEY=<cle secrete pour le site>
COMFYUI_HOST=127.0.0.1
COMFYUI_PORT=8188
GRADIO_AUTH_USER=eric
GRADIO_AUTH_PASS=<mot de passe>
COMFYUI_PATH=C:\ComfyUI    # Chemin vers l'installation ComfyUI
```

## Les 3 modules metier

### 1. Stickers (CPU - pas besoin de ComfyUI)
- **Pipeline** : PNG transparent -> detection contour alpha -> stroke/fond perdu (3mm@300dpi = ~35px) -> shader holographic/glossy
- **API** : `POST /api/v1/stickers/process` (multipart: image + shader_type + stroke_color_hex)
- **Auth** : Header `X-API-Key`
- **Code** : `app/modules/stickers/` (contour.py, stroke.py, shader.py)

### 2. Prints/Mockup (GPU - necessite ComfyUI)
- **Pipeline** : Upload affiche -> ComfyUI (ControlNet depth + SDXL) -> mockup salon
- **API** : `POST /api/v1/prints/mockup` (multipart: image + scene_prompt)
- **Workflow ComfyUI** : `comfyui/workflows/controlnet_mockup.json`
- **Code** : `app/modules/prints/mockup_generator.py`

### 3. Real Estate / Lens (mixte CPU+GPU)
- **Pipeline HDR** : 3-5 brackets -> fusion Mertens -> correction perspective -> white balance -> window pull (SAM/GPU) -> sky replacement (SDXL/GPU) -> export Centris (3500px, JPEG <9Mo)
- **Dashboard seulement** (pas d'API REST pour l'instant)
- **Code** : `app/modules/realestate/`

### 4. Chat (CPU via Ollama)
- **API** : `POST /api/v1/chat` et `POST /api/v1/chat/stream` (SSE)
- **Modele** : Mistral 7B quantise (q4_K_M), CPU-only
- **Code** : `app/api/routes.py` (endpoints) + `app/ui/chat_ui.py` (dashboard)

## ComfyUI - Installation et configuration

ComfyUI est installe **separement** du repo (pas dans le venv du projet). Le serveur Massive IA s'y connecte via HTTP/WebSocket.

### Installation ComfyUI (si pas fait)
```batch
cd C:\
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
python -m venv venv
venv\Scripts\activate
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
```

### Lancer ComfyUI
```batch
cd C:\ComfyUI
venv\Scripts\activate
python main.py --listen 127.0.0.1 --port 8188
```

### Verifier la connexion
```batch
curl http://127.0.0.1:8188/system_stats
```

### Modeles necessaires
Placer dans `C:\ComfyUI\models\` :
- `checkpoints/` : SDXL base (sd_xl_base_1.0.safetensors)
- `controlnet/` : ControlNet depth pour SDXL
- `sam/` : SAM ViT-H (sam_vit_h_4b8939.pth)

### Mettre a jour .env
```
COMFYUI_PATH=C:\ComfyUI
```

## Client ComfyUI (comment ca marche)

Le fichier `app/core/comfyui_client.py` est un client async qui :
1. Soumet un workflow JSON via `POST /prompt`
2. Ecoute la progression via WebSocket (`/ws?clientId=X`)
3. Recupere les images via `GET /history/{id}` + `GET /view`

Usage type dans un module :
```python
async with ComfyUIClient() as client:
    # Health check
    if not await client.health_check():
        raise RuntimeError("ComfyUI down")

    # Upload une image
    info = await client.upload_image(raw_bytes, "input.png", subfolder="massive-ia")

    # Executer un workflow depuis un fichier JSON avec des overrides
    images = await client.run_workflow_from_file(
        Path("comfyui/workflows/mon_workflow.json"),
        overrides={"node_id": {"param": value}},
    )
```

## Commandes de developpement

### Lancer tout
```batch
scripts\start.bat
```
Cela lance Ollama (CPU) + ComfyUI (GPU) + FastAPI+Gradio (port 8000).

### Lancer le serveur seul (sans ComfyUI/Ollama)
```batch
cd massive-ia
call venv\Scripts\activate
python -m app.main
```

### Tests
```batch
call venv\Scripts\activate
pytest tests/ -v
```

### Lint
```batch
ruff check app/
```

### Tunnel Cloudflare (acces distant)
```batch
scripts\tunnel.bat
```
Expose :
- `api.massivemedias.com` -> localhost:8000 (API)
- `lens.massivemedias.com` -> localhost:8000 (Dashboard)

Tunnel ID : `32328563-4202-4a7a-9b49-fecce4a5976f`
Credentials : `C:\Users\Maudite Machine\.cloudflared\<tunnel-id>.json`

## Git workflow

Le repo est sur **GitHub** : `massivemedias/Massiveia`

```batch
REM Mettre a jour depuis GitHub (changements du Mac)
git pull origin main

REM Apres des modifications
git add -A
git commit -m "description"
git push origin main
```

Le Mac clone le meme repo. Les push/pull synchronisent les deux machines.

**Ne PAS commiter** : `.env`, `venv/`, `data/`, `logs/`, `comfyui/models/`

## Regles pour Claude

1. **Python 3.10** obligatoire (compatibilite PyTorch CUDA)
2. **Jamais toucher la VRAM Ollama** : `OLLAMA_NUM_GPU=0` toujours
3. **Type hints** partout, style Google pour les docstrings
4. **Loguru** pour le logging (pas print, pas logging stdlib)
5. **httpx async** pour les clients HTTP (pas requests)
6. **Pydantic v2** pour les schemas
7. **OpenCV** (cv2) pour le traitement image, **pas** PIL sauf si necessaire
8. Les workflows ComfyUI sont des JSON dans `comfyui/workflows/` - ne pas les modifier sans comprendre le format API ComfyUI
9. **Tester** que ComfyUI est up avant d'utiliser les features GPU : `await client.health_check()`
10. L'API REST est protegee par `X-API-Key` - ne jamais exposer la cle
11. Le dashboard Gradio est protege par login/password
12. **Ne pas creer de fichiers inutiles** - editer l'existant
13. **Chemins Windows** : utiliser `Path` de pathlib, pas de `/` hardcodes

## Troubleshooting courant

### ComfyUI ne repond pas
```batch
REM Verifier si le process tourne
tasklist | findstr python
REM Verifier le port
netstat -an | findstr 8188
REM Relancer
cd C:\ComfyUI && venv\Scripts\activate && python main.py --listen 127.0.0.1 --port 8188
```

### CUDA out of memory
```batch
REM Verifier que Ollama n'utilise pas le GPU
set OLLAMA_NUM_GPU=0
REM Verifier la VRAM
nvidia-smi
```

### Le site ne se connecte pas a l'API
1. Verifier que le tunnel est actif : `scripts\tunnel.bat`
2. Verifier le health : `curl http://localhost:8000/health`
3. Verifier la cle API dans `.env`

### Erreur import module
```batch
REM S'assurer d'etre dans le bon venv
cd massive-ia
call venv\Scripts\activate
pip install -r requirements.txt
```

## Endpoints de reference rapide

| Methode | Path | Description | Auth |
|---------|------|-------------|------|
| GET | `/health` | Status services | Non |
| GET | `/dashboard` | Interface Gradio | Login |
| POST | `/api/v1/stickers/process` | Pipeline sticker | X-API-Key |
| POST | `/api/v1/prints/mockup` | Mockup ControlNet+SDXL | X-API-Key |
| POST | `/api/v1/chat` | Chat Ollama | X-API-Key |
| POST | `/api/v1/chat/stream` | Chat SSE streaming | X-API-Key |
