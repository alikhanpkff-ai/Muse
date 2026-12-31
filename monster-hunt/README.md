# Monster Hunt — 15s Cinematic

Dark-fantasy monster-hunting short film, built in Blender (Python), rendered
on GitHub Actions. Hero models are real professionally modelled Sketchfab
assets (CC Attribution, see ASSETS.md): "The Forgotten Knight" by dark_igorek
and "Zagmatorah - An Ancient Dragon" by Seth Santos. 15 seconds, 24 fps, 360 frames, H.264 MP4 with
original synthesized sound design/music.

## Sequence
- 0–3s: dark forest establish, hunter enters with lantern, creature approaches
- 3–6s: creature reveal + roar
- 6–11s: claw attack, hunter dodge-roll, debris/dust burst, tree falls
- 11–15s: final confrontation, hunter raises glowing greatsword, creature roars

## Reproduce
Local validation:
```bash
bash scripts/fetch_assets.sh          # CC0 Poly Haven assets
RES_X=640 RES_Y=360 SAMPLES=16 TEST_FRAME=110 SAVE_BLEND=1 \
  blender -b --factory-startup --python scripts/build_scene_hero.py --python scripts/render_chunk.py
python3 scripts/make_audio.py         # needs numpy, scipy
```
Full render on GitHub Actions:
1. Create a GitHub Release tagged `hero-assets-v1` and upload
   `the_forgotten_knight.glb` + `zagmatorah_ancient_dragon.glb` +
   all seven `extra-*.glb` models from `assets/extra/` as release assets
   (exact list/sizes in PROGRESS.md).
2. Add `render-film.yml` as `.github/workflows/render-film.yml`.
3. Dispatch "Render Monster Hunt Film" with defaults 1280x720, 24 samples.
The workflow downloads hero GLBs from the release (CC BY — credits in ASSETS.md). 18 matrix jobs render 20 frames each; the
assembly job grades, muxes audio, and uploads `monster-hunt-final` artifact
(final MP4 + poster).

Local full render (slow, not recommended):
```bash
blender -b --factory-startup --python scripts/build_scene_hero.py --python scripts/render_chunk.py
bash scripts/assemble.sh
```

## Files
- `scripts/build_scene_hero.py` — entire scene: imported hero knight+dragon (rig animation), forest, lighting, fog, particles, camera, compositor. Optional extra models in `assets/extra/*.glb` are auto-placed by filename
- `scripts/render_chunk.py` — frame-range / test-frame rendering
- `scripts/fetch_assets.sh` — CC0 asset download
- `scripts/make_audio.py` — original synthesized soundtrack
- `scripts/assemble.sh` — grade + encode final MP4
- `render-film.yml` — GitHub Actions pipeline (copy to .github/workflows/)
- `ASSETS.md` — asset sources and licenses
- `PROGRESS.md` — production log and benchmark numbers
