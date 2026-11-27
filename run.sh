#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

# run.sh [--made] [--notebook] [--seconds N]: the whole film, from the score to work/made/three_dots.mp4.
#
#   ./run.sh              everything from nothing: every picture painted, every portrait sung. Needs a 24 GB card.
#   ./run.sh --made       the pictures and clips are fetched as they were made for the film, and only the film is made
#                         from them. No card and no ComfyUI.
#   ./run.sh --notebook   the same film as a notebook to read and run cell by cell, served to this computer only
#                         (with --made or without).
#   ./run.sh --seconds N  only the film's first N seconds: a quick run-through of every step.
#
# Two containers. ComfyUI paints and animates; it has the card, no network, no capabilities and a read-only root, and can
# write only its own output folder. The other holds Lip Service, the pen and the film's code, and runs three_dots.py; the two
# share one folder and a network with no way out. Only the first step, the fetch, reaches the internet.
#
# THREE_DOTS_WORK: where everything is kept (default ./work; about 45 GB with the models).
# THREE_DOTS_MODELS: a ComfyUI models folder to use instead of fetching into the work folder.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=${THREE_DOTS_WORK:-$here/work}
models=${THREE_DOTS_MODELS:-$work/comfy/models}
me="$(id -u):$(id -g)"
made=; notebook=; rest=()
for a in "$@"; do
  case "$a" in
    --made) made=1 ;;
    --notebook) notebook=1 ;;
    *) rest+=("$a") ;;
  esac
done
case " ${rest[*]-} " in *" --seconds"*) [ -z "$made" ] || { echo "--seconds asks for shorter singing clips than the made ones, which would have to be sung again: use it without --made" >&2; exit 1; } ;; esac
mkdir -p "$work/comfy/input" "$work/comfy/output" "$work/comfy/custom_nodes" "$work/home" "$work/made" "$work/lipservice" "$models"

if [ -z "$made" ]; then
  used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
  [ "$used" -lt 3072 ] || { echo "the card is busy ($used MiB in use): not starting" >&2; exit 1; }
  docker build -q -t three-dots-comfy -f "$here/docker/comfy.Dockerfile" "$here/docker"
fi
docker build -q -t three-dots-film -f "$here/docker/film.Dockerfile" "$here"
film=(--user "$me" -e HOME=/work/home -e LIPSERVICE_CACHE=/work/lipservice -e THREE_DOTS_WORK=/work
      -v "$work:/work" -v "$models:/work/comfy/models")

# 1. what the network has to give, each file checked against its sha256: the only step on the open network
docker run --rm "${film[@]}" -v "$here:/src:ro" three-dots-film python fetch.py /work ${made:+--made}

# 2. ComfyUI, confined (not needed when everything it would make has been fetched)
docker network inspect three-dots >/dev/null 2>&1 || docker network create --internal three-dots >/dev/null
if [ -z "$made" ]; then
  docker rm -f three-dots-comfy >/dev/null 2>&1 || true
  docker run -d --name three-dots-comfy --network three-dots --network-alias comfy \
    --gpus all --user "$me" --cap-drop ALL --security-opt no-new-privileges \
    --read-only --tmpfs /tmp:rw,noexec,nosuid,size=2g --memory 24g --memory-swap 24g --pids-limit 1024 \
    -e HOME=/work/home \
    -v "$work/comfy:/work/comfy" -v "$work/home:/work/home" \
    -v "$work/comfy/input:/work/comfy/input:ro" -v "$work/comfy/custom_nodes:/work/comfy/custom_nodes:ro" -v "$models:/work/comfy/models:ro" \
    three-dots-comfy >/dev/null
  trap 'docker logs three-dots-comfy > "$work/comfy.log" 2>&1; docker rm -f three-dots-comfy >/dev/null' EXIT
  for i in $(seq 1 120); do
    docker run --rm --network three-dots "${film[@]}" -v "$here:/src:ro" three-dots-film python -c 'import urllib.request; urllib.request.urlopen("http://comfy:8188/system_stats", timeout=2)' 2>/dev/null && break
    [ "$(docker inspect -f '{{.State.Running}}' three-dots-comfy)" = true ] || { echo "ComfyUI stopped: see $work/comfy.log" >&2; exit 1; }
    [ "$i" = 120 ] && { echo "ComfyUI not up" >&2; exit 1; }
    sleep 2
  done
fi

# 3. the film: straight through, or as a notebook
if [ -z "$notebook" ]; then
  docker run --rm --network three-dots "${film[@]}" -v "$here:/src:ro" three-dots-film python three_dots.py ${rest[@]+"${rest[@]}"}
else
  # The notebook is served to this computer only. Its container is on the ordinary network, for that, and joined to
  # ComfyUI's closed one; this folder is mounted writable, so that what is changed in the notebook is saved here.
  docker rm -f three-dots-notebook >/dev/null 2>&1 || true
  docker create --name three-dots-notebook -p 127.0.0.1:8888:8888 "${film[@]}" -v "$here:/src" three-dots-film \
    jupyter lab --ip 0.0.0.0 --port 8888 --no-browser --ServerApp.root_dir=/src >/dev/null
  docker network connect three-dots three-dots-notebook
  echo "the notebook: open the http://127.0.0.1:8888/lab?token=... address printed below, then three_dots.ipynb   (Ctrl-C here stops it)"
  docker start -a three-dots-notebook
  docker rm -f three-dots-notebook >/dev/null
fi
