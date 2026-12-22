"""Seedance video for ComfyUI with a spending limit."""
import datetime
import json
import os
import re
import time
import urllib.parse
from pathlib import Path

import folder_paths
from comfy.model_management import throw_exception_if_processing_interrupted
from comfy_api.input_impl import VideoFromFile

from . import seedance as sd

MODELS = ["seedance-2.5-yh"] + [m for m in sd.PRICES if m != "seedance-2.5-yh"]
RESOLUTIONS = ["480p", "720p", "1080p", "4k"]
DONE_BAD = {"failed", "cancelled", "expired"}


def folder():
    path = Path(folder_paths.get_output_directory()) / "seedance"
    path.mkdir(parents=True, exist_ok=True)
    if not os.environ.get("SEEDANCE_LEDGER"):
        os.environ["SEEDANCE_LEDGER"] = str(path / "ledger.json")
    return path


def pause(seconds):
    """Sleep in short steps so the Cancel button works."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        throw_exception_if_processing_interrupted()
        time.sleep(min(0.5, max(0, end - time.monotonic())))


def clip_inputs(resolution="720p"):
    return {
        "model": (MODELS,),
        "resolution": (RESOLUTIONS, {"default": resolution}),
        "seconds": ("INT", {"default": 5, "min": 4, "max": 30}),
    }


class SeedanceCost:
    CATEGORY = "video/seedance"
    FUNCTION = "run"
    RETURN_TYPES = ("STRING", "FLOAT")
    RETURN_NAMES = ("summary", "usd_total")
    OUTPUT_NODE = True
    DESCRIPTION = "Prices a set of shots, retakes included. Free, needs no API key."

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {**clip_inputs(),
                             "shots": ("INT", {"default": 1, "min": 1, "max": 10000}),
                             "takes_per_shot": ("INT", {"default": 3, "min": 1, "max": 100})}}

    def run(self, model, resolution, seconds, shots, takes_per_shot):
        one = sd.cost(model, resolution, seconds)
        total = round(one * shots * takes_per_shot, 4)
        text = (f"{shots} x {seconds}s x {takes_per_shot} takes on {model} at {resolution}: about ${total:.2f} "
                f"(${one:.4f} per take, prices checked {sd.PRICES_CHECKED})")
        return {"ui": {"text": [text]}, "result": (text, total)}


class SeedanceVideo:
    CATEGORY = "video/seedance"
    FUNCTION = "run"
    RETURN_TYPES = ("VIDEO", "STRING", "STRING")
    RETURN_NAMES = ("video", "task_id", "cost")
    DESCRIPTION = "PAID. Generates one Seedance clip through PxRouter and stops before it passes your limits."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                **clip_inputs(),
                "aspect_ratio": (sd.RATIOS,),
                "audio": ("BOOLEAN", {"default": False}),
                "max_usd_this_clip": ("FLOAT", {"default": 0.5, "min": 0, "max": 100, "step": 0.05}),
                "total_budget_usd": ("FLOAT", {"default": 3, "min": 0, "max": 100000, "step": 1,
                                               "tooltip": "Counts every clip this node has made."}),
                "take": ("INT", {"default": 1, "min": 1, "max": 10000,
                                 "tooltip": "Raise it to pay for another take with the same settings."}),
            },
            "optional": {
                "first_frame_url": ("STRING", {"default": "", "tooltip": "Public https image link"}),
                "resume_task_id": ("STRING", {"default": "", "tooltip": "Fetch a clip you already paid for instead of making a new one."}),
            },
        }

    def run(self, prompt, model, resolution, seconds, aspect_ratio, audio, max_usd_this_clip, total_budget_usd,
            take, first_frame_url="", resume_task_id=""):
        out = folder()
        task_id = resume_task_id.strip()
        if task_id:
            if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,200}", task_id):
                raise sd.Stop("That is not a valid task ID.")
            note = "Resumed, no new charge"
        else:
            task_id, usd = self.start(prompt, model, resolution, seconds, aspect_ratio, audio, max_usd_this_clip,
                                      total_budget_usd, first_frame_url.strip())
            note = f"About ${usd:.4f}, ${sd.spent(sd.load_ledger()):.2f} used of ${total_budget_usd:.2f}"
        path = out / (re.sub(r"[^A-Za-z0-9_-]", "_", task_id) + ".mp4")
        if not path.exists():
            self.wait(task_id)
            sd.download(task_id, path)
        return (VideoFromFile(str(path)), task_id, note)

    @staticmethod
    def start(prompt, model, resolution, seconds, ratio, audio, limit, budget, first_frame):
        if not prompt.strip():
            raise sd.Stop("Write a prompt first.")
        if first_frame and not first_frame.startswith("https://"):
            raise sd.Stop("first_frame_url must be a public https link.")
        usd = sd.cost(model, resolution, seconds)
        if usd > limit:
            raise sd.Stop(f"This clip costs about ${usd:.4f}, over your ${limit:.2f} limit. Nothing was submitted.")
        rows = sd.load_ledger()
        used = sd.spent(rows)
        if used + usd > budget:
            raise sd.Stop(f"About ${usd:.4f} plus ${used:.4f} already used is over your ${budget:.2f} budget. Nothing was submitted.")
        body = {"model": model, "prompt": prompt, "seconds": seconds, "resolution": resolution, "aspect_ratio": ratio,
                "generate_audio": audio}
        if first_frame:
            body["input_reference"] = first_frame
        task_id = sd.submit(body)
        rows.append({"id": task_id, "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                     "model": model, "resolution": resolution, "seconds": seconds, "usd": round(usd, 4),
                     "prompt": prompt, "status": "queued", "kept": False})
        sd.save_ledger(rows)
        print(f"[Seedance] Started {task_id}, about ${usd:.4f}")
        return task_id, usd

    @staticmethod
    def wait(task_id, minutes=30):
        every = float(os.environ.get("SEEDANCE_POLL", "10"))
        end = time.monotonic() + minutes * 60
        while True:
            throw_exception_if_processing_interrupted()
            with sd.get("/v1/videos/" + urllib.parse.quote(task_id, safe="")) as res:
                data = json.load(res)
            status = data.get("status", "unknown")
            sd.set_status(task_id, status=status)
            if status == "succeeded":
                return
            if status in DONE_BAD:
                raise sd.Stop(f"Task {task_id} {status}. {(data.get('error') or {}).get('message', '')}".strip())
            if time.monotonic() > end:
                raise sd.Stop(f"Still {status} after {minutes} minutes. Put {task_id} in resume_task_id to fetch it later. "
                              "Do not start it again.")
            pause(every)


NODE_CLASS_MAPPINGS = {"SeedanceBudgetCost": SeedanceCost, "SeedanceBudgetVideo": SeedanceVideo}
NODE_DISPLAY_NAME_MAPPINGS = {"SeedanceBudgetCost": "Seedance Cost (free)", "SeedanceBudgetVideo": "Seedance Video (PxRouter, paid)"}
