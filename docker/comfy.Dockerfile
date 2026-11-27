# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

# ComfyUI by itself: its own nodes and nothing added.
FROM pytorch/pytorch:2.7.1-cuda12.8-cudnn9-runtime
ARG COMFYUI=v0.36.0
# gcc: comfy-kitchen compiles a C helper when ComfyUI starts
RUN apt-get update && apt-get install -y --no-install-recommends git gcc libc6-dev && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch "$COMFYUI" https://github.com/comfyanonymous/ComfyUI /app/ComfyUI
WORKDIR /app/ComfyUI
# keep the base image's torch; take the rest of ComfyUI's requirements around it
RUN pip freeze | grep -E '^(torch|torchvision|torchaudio)==' > /tmp/keep.txt \
 && pip install --no-cache-dir -c /tmp/keep.txt --extra-index-url https://download.pytorch.org/whl/cu128 -r requirements.txt
ENV HOME=/work/home
# --disable-api-nodes: no node that calls a paid service. --cache-none: a model leaves the card once nothing later needs it.
CMD ["python", "main.py", "--listen", "0.0.0.0", "--port", "8188", "--base-directory", "/work/comfy", "--disable-auto-launch", "--disable-api-nodes", "--cache-none"]
