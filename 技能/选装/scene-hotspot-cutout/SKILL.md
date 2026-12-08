---
name: scene-hotspot-cutout
description: >-
  Local SAM 2.1 desktop cutout for game/animation scene images: click subjects,
  export full-frame RGBA PNGs and hotspots.json. Use when the user mentions
  scene hotspot cutout, SAM2 cutout, 场景热点抠图, 抠图工具, hit mask export,
  or scene-hotspot-cutout.
---

# Scene Hotspot Cutout（场景热点抠图）

Lightweight **local** toolkit for indie / AI-game hobbyists: **tkinter desktop app** + Meta **SAM 2.1** (no cloud segmentation API, no Gradio). Default entry on Windows is a double-click `.bat`.

Tool source (install & run here):

https://github.com/lsyjwei/scene-hotspot-cutout

This Skill teaches the Agent how to start the tool and coach point-and-click export. It is **not** the Python package itself.

## Project root

After clone, the repository root **is** the tool root (`scene-hotspot-cutout/`).

Use relative paths. Do not hard-code machine-specific absolute paths.

## Agent behavior

1. **Start**: open the tool repo, or run `启动抠图工具.bat` /  
   `.\.venv\Scripts\python.exe desktop_app.py` (Unix: `.venv/bin/python desktop_app.py`).
2. **Explain usage**: follow「点选口令」below; models are SAM2.1 `tiny` / `small`, not chat LLMs.
3. **Feed games**: exports are full-frame RGBA hit masks; registration is manual (see tool README).
4. **Out of scope**: Gradio / Web UI, full matting, video tracking, cloud SAM APIs, clicking inside a GUI the Agent cannot see.

## Setup checklist

```
- [ ] Clone https://github.com/lsyjwei/scene-hotspot-cutout
- [ ] Python venv + `pip install -r requirements.txt`
- [ ] `checkpoints/sam2.1_hiera_tiny.pt` (optional: small)
- [ ] Windows: double-click 启动抠图工具.bat → desktop window (not a browser)
```

Missing weights / venv → point to the tool README.

## 点选口令（给用户）

1. Open image → **导出收紧 = 0** → model may use **small** (slower, cleaner edges).
2. Place **1–3 positive points** on the torso first, then edges; avoid 15–20 green dots.
3. If the mask breaks:「撤销上一点」or「清空当前点」(negative points recompute the whole image).
4. When happy: tighten **1–2** →「重新清理」→「保存当前主体」→「导出全部」.
5. Output: `outputs/<timestamp>/{label}.png` + `hotspots.json`.

## Export contract

See [reference.md](reference.md) for `hotspots.json` fields, full-frame RGBA, model tiers, and failure troubleshooting.

## Trigger map

| User says | Agent does |
|-----------|------------|
| Open / start cutout tool | Open tool repo or run bat; confirm desktop window |
| How to click / tips | Repeat「点选口令」; link tool README |
| Feed game / hit mask / hit_url | Full-frame RGBA + manual path registration |
| Bad edges / jumping mask | Fewer points, tighten 0, try small |
| Install / download | Clone tool repo + README weight URLs |
