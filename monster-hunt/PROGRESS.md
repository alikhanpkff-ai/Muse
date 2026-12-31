# Monster Hunt — Production Progress

Updated: 2026-12-31

## Status
- [x] Audio: original synthesized soundtrack, exactly 15.0s, 48kHz stereo, -14 LUFS (scripts/make_audio.py)
- [x] Asset research: Poly Haven CC0 (forest HDRI, ground/bark PBR, boulder/stump/mossy rock models); ambientCG CC0 textures. See ASSETS.md.
- [x] Scene build script: procedural detailed hunter + monster, forest, fog, particles, animation, camera (scripts/build_scene.py)
- [x] Render workflow prepared: render-film.yml (12 matrix chunks x 30 frames + assembly job) — READY for parent to add as .github/workflows/render-film.yml and dispatch
- [ ] Test frame validation + benchmark (in progress locally)
- [ ] Push project to repo monster-hunt/
- [ ] Dispatch Actions render (360 frames)
- [ ] Assemble + QC final MP4

## Render decision (to finalize after benchmark)
Target 1920x1080 Cycles is likely too slow on 4-CPU runners for 360 frames;
workflow defaults 1280x720, 64 adaptive samples, OIDN denoise, motion blur, DOF.
12 parallel chunks x 30 frames. Inputs allow overriding resolution/samples at dispatch.

## Notes
- Final frames render on GitHub Actions per Mike; local only for build/validate/benchmark.
- Muse's GitHub app cannot write .github/workflows/*; parent adds render-film.yml via browser.
