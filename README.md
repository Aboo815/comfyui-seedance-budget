# Seedance Budget for ComfyUI

[中文](README.zh-CN.md)

Two nodes for Seedance 2.0, 2.5 and 2.6 video. One tells you what a set of shots will cost, retakes included. The other generates clips and stops before it passes your budget.

| Node | What it does | Paid |
| --- | --- | --- |
| **Seedance Cost (free)** | Prices shots × seconds × takes | No, no key needed |
| **Seedance Video (PxRouter, paid)** | Generates a clip and outputs `VIDEO` for Save Video or any other video node | Yes |

## Install

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/Aboo815/comfyui-seedance-budget
```

Restart ComfyUI. There is nothing else to install. The nodes are under **video/seedance**.

To generate, set your key as an environment variable before you start ComfyUI:

```bash
export PXROUTER_API_KEY="your key"      # Windows: set PXROUTER_API_KEY=your key
```

The key is never a node input, so it cannot end up in a workflow you share.

## How spending is limited

- `max_usd_this_clip` and `total_budget_usd` are checked before anything is submitted. The total counts every clip recorded in `output/seedance/ledger.json`.
- Queueing the same settings again reuses the clip while ComfyUI is running. Raise `take` when you want to pay for another version.
- After you restart ComfyUI, queueing the same settings makes a new paid clip. To get an earlier one back, put its ID in `resume_task_id`.
- Cancel stops the waiting, not the task you already paid for. Its ID is in the ComfyUI log and the ledger, so you can resume it within 24 hours.
- A failed submit is never retried, because a lost reply may still be a paid task.

Costs are estimates from the price table in `seedance.py`, checked on 22 December 2026.

## What to know first

- Clips are generated through [PxRouter](https://pricing.pxrouter.com/?utm_source=github&utm_medium=readme&utm_campaign=comfyui_node)'s value line, a third-party channel and not official direct access. Start with a small top-up (minimum $3) and test your own prompts.
- `first_frame_url` must be a public https link. This version does not upload local images.
- Version 0.1.0 was tested in ComfyUI against a mock API. It has not yet been checked with a paid generation.
- This project is made by people who work with PxRouter.

More free tools: [pricing.pxrouter.com/tools](https://pricing.pxrouter.com/tools/)

MIT licensed.
