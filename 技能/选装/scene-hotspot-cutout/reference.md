# Scene Hotspot Cutout — Reference

## Models

| Tier | Weight file | Config |
|------|-------------|--------|
| tiny (default) | `checkpoints/sam2.1_hiera_tiny.pt` | `configs/sam2.1/sam2.1_hiera_t.yaml` |
| small | `checkpoints/sam2.1_hiera_small.pt` | `configs/sam2.1/sam2.1_hiera_s.yaml` |

Implemented in the tool repo: `src/sam_engine.py` (SAM2 ImagePredictor; iterative refine via previous low-res logits).

Weight downloads (Meta public files):

```text
https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_tiny.pt
https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt
```

## hotspots.json

```json
{
  "image": "source.png",
  "width": 1024,
  "height": 576,
  "hotspots": [
    {
      "id": "label",
      "label": "label",
      "png": "label.png",
      "bbox": [x, y, w, h],
      "polygon": [[x, y]],
      "normalized_polygon": [[nx, ny]]
    }
  ]
}
```

- `polygon`: pixel coords; `normalized_polygon`: relative to width/height ∈ [0,1]
- PNG: **full-frame** RGBA, same size as the source; soft-edge alpha (not hard cut)
- Game hit mask: non-transparent pixels ≈ clickable; path must be registered manually in the game/config (e.g. `hit_url`)

## Key files (tool repo)

| File | Role |
|------|------|
| `启动抠图工具.bat` | Windows launcher |
| `desktop_app.py` | Desktop UI |
| `src/export_utils.py` | Export |
| `src/mask_utils.py` | Morphology / connected components |
| `skill/SKILL.md` | In-repo Skill copy (same content family as this package) |

## Failure checklist

| Symptom | Fix |
|---------|-----|
| Positive points wipe the torso mask | Clear points; fewer torso points; tighten=0; iterative refine is on |
| Foot fragments / warm fringe | small + tighten 1–2 before export +「重新清理」 |
| Hair frizz | Intrinsic: not a matting tool; accept or retouch later |
