# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""fetch.py WORK [--made]: what the film needs from the network, each file from the address written beside its sha256 and checked against it.
The only step that uses the network. A file already there with the right sha256 is kept.

As it stands: the model files of models.json, to paint and animate everything from nothing.
With --made: the pictures and clips already painted and sung (made.json), and no model files. The film is then made from those."""
import hashlib, json, os, subprocess, sys, tarfile, urllib.request

work = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))


def sha256(file):
    h = hashlib.sha256()
    with open(file, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def fetch(m, to):
    if os.path.exists(to) and sha256(to) == m["sha256"]:
        print("have", m["name"]); return
    os.makedirs(os.path.dirname(to), exist_ok=True)
    print("fetching", m["name"], flush=True)
    with urllib.request.urlopen(urllib.request.Request(m["url"], headers={"User-Agent": "three-dots"})) as r, open(to + ".part", "wb") as f:
        while b := r.read(1 << 22):
            f.write(b)
    got = sha256(to + ".part")
    if got != m["sha256"]:
        os.remove(to + ".part")
        raise SystemExit(f"{m['name']}: sha256 is {got}, not {m['sha256']}")
    os.replace(to + ".part", to)


if "--made" in sys.argv:
    m = json.load(open(os.path.join(here, "made.json")))
    tar = os.path.join(work, m["name"])
    fetch(m, tar)
    with tarfile.open(tar) as t:
        t.extractall(os.path.join(work, "made"), filter="data")    # plain files under made/ and nothing else
else:
    for m in json.load(open(os.path.join(here, "models.json"))):
        fetch(m, os.path.join(work, "comfy", "models", m["directory"], m["name"]))

# Lip Service's voices: its own fetch, which checks each file against its manifest
subprocess.run(["lipservice", "fetch"], check=True, env={**os.environ, "LIPSERVICE_CACHE": os.path.join(work, "lipservice")})
