# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

# Everything that is not ComfyUI: the song (Lip Service), the pen (libmypaint), the film's own code, ffmpeg.
FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg gcc libc6-dev libmypaint-dev mypaint-brushes && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
WORKDIR /src
