# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The film as YouTube wants it.

YouTube encodes every upload again. It keeps its better codec (VP9 or AV1) for uploads of 1440 lines and more, and gives
smaller ones a coarser H.264: so the film is enlarged to 2560 x 1440 before it goes up, and is then served better at every
size, 720 lines included. The sound goes up at 48 kHz, as its guidelines ask.
"""
import subprocess
from .steps import at

GAIN = 1.2                                        # dB: the song's highest peak comes to 1 dB under full; nothing is compressed or limited


def youtube(path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", at("three_dots.mp4"),
                    "-vf", "scale=2560:1440:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv",
                    "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
                    "-bf", "2", "-g", "12", "-flags", "+cgop",              # two B frames, a closed group every half second
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                    "-af", f"volume={GAIN}dB", "-ar", "48000", "-c:a", "aac", "-b:a", "384k",
                    "-movflags", "+faststart", path], check=True)
