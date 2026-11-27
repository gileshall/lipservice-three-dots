# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""The three graphs the film is made with, each built from ComfyUI's own nodes.

paint:   words to a picture                          (Krea 2 turbo)
repaint: a picture, repainted where a mask is white  (Krea 2 turbo)
sing:    a still and a voice to a singing portrait   (Wan 2.2 S2V)
"""

KREA = {
    "unet": ("UNETLoader", {"unet_name": "krea2_turbo_fp8_scaled.safetensors", "weight_dtype": "default"}),
    "clip": ("CLIPLoader", {"clip_name": "qwen3vl_4b_fp8_scaled.safetensors", "type": "krea2", "device": "default"}),
    "vae": ("VAELoader", {"vae_name": "qwen_image_vae.safetensors"}),
}
TURBO = {"steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple"}     # the turbo model's own settings


def graph(nodes):
    return {name: {"class_type": kind, "inputs": inputs} for name, (kind, inputs) in nodes.items()}


def paint(prompt, width, height, seed, save):
    """A picture from words."""
    return graph({
        **KREA,
        "text": ("CLIPTextEncode", {"clip": ["clip", 0], "text": prompt}),
        "none": ("ConditioningZeroOut", {"conditioning": ["text", 0]}),
        "blank": ("EmptyLatentImage", {"width": width, "height": height, "batch_size": 1}),
        "sample": ("KSampler", {"model": ["unet", 0], "positive": ["text", 0], "negative": ["none", 0], "latent_image": ["blank", 0], "seed": seed, "denoise": 1.0, **TURBO}),
        "image": ("VAEDecode", {"samples": ["sample", 0], "vae": ["vae", 0]}),
        "save": ("SaveImage", {"images": ["image", 0], "filename_prefix": save}),
    })


def repaint(start, mask, prompt, strength, seed, save):
    """A picture repainted where the mask is white. strength: 0 leaves the start as it is, 1 paints it new.
    mask None repaints all of it."""
    nodes = {
        **KREA,
        "text": ("CLIPTextEncode", {"clip": ["clip", 0], "text": prompt}),
        "none": ("ConditioningZeroOut", {"conditioning": ["text", 0]}),
        "start": ("LoadImage", {"image": start}),
        "seen": ("VAEEncode", {"pixels": ["start", 0], "vae": ["vae", 0]}),
        "sample": ("KSampler", {"model": ["unet", 0], "positive": ["text", 0], "negative": ["none", 0], "latent_image": ["seen", 0], "seed": seed, "denoise": strength, **TURBO}),
        "image": ("VAEDecode", {"samples": ["sample", 0], "vae": ["vae", 0]}),
        "save": ("SaveImage", {"images": ["image", 0], "filename_prefix": save}),
    }
    if mask is not None:
        nodes["mask_in"] = ("LoadImage", {"image": mask})
        nodes["mask"] = ("ImageToMask", {"image": ["mask_in", 0], "channel": "red"})
        nodes["masked"] = ("SetLatentNoiseMask", {"samples": ["seen", 0], "mask": ["mask", 0]})
        nodes["sample"][1]["latent_image"] = ["masked", 0]
    return graph(nodes)


WAN_NOT = "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走"   # Wan's stock list of what not to paint
CHUNK = 77          # frames the model makes at a time
SING_FPS = 16


def sing(still, box, stem, prompt, frames, save):
    """A still that sings a voice. box: the singer's part of the still (x, y, width, height).
    The model makes 77 frames at a time, so the song is sung in chunks, each carried on from all before it."""
    x, y, w, h = box
    nodes = {
        "unet": ("UNETLoader", {"unet_name": "wan2.2_s2v_14B_fp8_scaled.safetensors", "weight_dtype": "default"}),
        "clip": ("CLIPLoader", {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}),
        "vae": ("VAELoader", {"vae_name": "wan_2.1_vae.safetensors"}),
        "ears": ("AudioEncoderLoader", {"audio_encoder_name": "wav2vec2_large_english_fp16.safetensors"}),
        "model": ("ModelSamplingSD3", {"model": ["unet", 0], "shift": 8.0}),
        "pos": ("CLIPTextEncode", {"clip": ["clip", 0], "text": prompt}),
        "neg": ("CLIPTextEncode", {"clip": ["clip", 0], "text": WAN_NOT}),
        "still": ("LoadImage", {"image": still}),
        "crop": ("ImageCrop", {"image": ["still", 0], "x": x, "y": y, "width": w, "height": h}),
        "stem": ("LoadAudio", {"audio": stem}),
        "heard": ("AudioEncoderEncode", {"audio_encoder": ["ears", 0], "audio": ["stem", 0]}),
    }
    told = {"positive": ["pos", 0], "negative": ["neg", 0], "vae": ["vae", 0], "length": CHUNK, "audio_encoder_output": ["heard", 0], "ref_image": ["crop", 0]}
    sampler = {"model": ["model", 0], "steps": 20, "cfg": 6.0, "sampler_name": "uni_pc", "scheduler": "simple", "denoise": 1.0}
    chunks = -(-frames // CHUNK)
    so_far = None
    for n in range(chunks):
        if n == 0:
            nodes["e0"] = ("WanSoundImageToVideo", {**told, "width": w, "height": h, "batch_size": 1})
        else:
            nodes[f"e{n}"] = ("WanSoundImageToVideoExtend", {**told, "video_latent": [so_far, 0]})
        nodes[f"s{n}"] = ("KSampler", {**sampler, "seed": n, "positive": [f"e{n}", 0], "negative": [f"e{n}", 1], "latent_image": [f"e{n}", 2]})
        if n == 0:
            so_far = "s0"
        else:
            nodes[f"j{n}"] = ("LatentConcat", {"samples1": [so_far, 0], "samples2": [f"s{n}", 0], "dim": "t"})
            so_far = f"j{n}"
    nodes.update({
        # the first latent is doubled and the first three frames dropped: the decoder's own start-up frames
        "cut": ("LatentCut", {"samples": [so_far, 0], "dim": "t", "index": 0, "amount": 1}),
        "dbl": ("LatentConcat", {"samples1": ["cut", 0], "samples2": [so_far, 0], "dim": "t"}),
        "dec": ("VAEDecode", {"samples": ["dbl", 0], "vae": ["vae", 0]}),
        "frames": ("ImageFromBatch", {"image": ["dec", 0], "batch_index": 3, "length": frames}),
        "video": ("CreateVideo", {"images": ["frames", 0], "fps": float(SING_FPS)}),
        "save": ("SaveVideo", {"video": ["video", 0], "filename_prefix": save, "format": "mp4", "format.codec": "h264", "format.codec.encoding": "auto"}),
    })
    return graph(nodes)
