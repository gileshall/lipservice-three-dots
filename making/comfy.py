# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""ComfyUI as a painter and a singer: a graph goes in, files come out.

ComfyUI runs in its own container with no way out to the network. This side shares one folder
with it: what a graph reads is put under input/, what it saves is found under output/.
"""
import json, os, shutil, time, urllib.error, urllib.request

URL = os.environ.get("COMFY_URL", "http://comfy:8188")
BASE = os.environ.get("COMFY_BASE", "/work/comfy")          # ComfyUI's base folder, as this side sees it


def call(route, body=None):
    req = urllib.request.Request(URL + route, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ComfyUI refused {route}: {e.read().decode(errors='replace')}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"ComfyUI is not answering at {URL}: a step has to be painted or sung, and nothing is there to do it. "
                           "A run started with --made has no ComfyUI; run without --made to make every step from nothing.") from e


def give(file, name):
    """Put a file where a graph's LoadImage or LoadAudio finds it; the name to load it by."""
    to = os.path.join(BASE, "input", "three_dots", name)
    os.makedirs(os.path.dirname(to), exist_ok=True)
    shutil.copyfile(file, to)
    return "three_dots/" + name


def run(graph):
    """Run a graph to its end. Returns the files it saved, by the saving node's name."""
    job = call("/prompt", {"prompt": graph})["prompt_id"]
    while True:
        seen = call(f"/history/{job}")
        if job in seen and seen[job]["status"].get("completed") is not None:
            break
        time.sleep(1)
    entry = seen[job]
    if entry["status"]["status_str"] != "success":
        errors = [m[1] for m in entry["status"]["messages"] if m[0] == "execution_error"]
        raise RuntimeError("the graph failed: " + json.dumps(errors, indent=1))
    saved = {}
    for node, out in entry["outputs"].items():
        for item in out.get("images", []) + out.get("video", []):
            saved[node] = os.path.join(BASE, item["type"], item["subfolder"], item["filename"])
    return saved
