# Monster Hunt — Production Progress

Updated: 2026-12-31

## Status
- [x] Audio: original synthesized soundtrack, exactly 15.0s, 48kHz stereo, -14 LUFS (scripts/make_audio.py)
- [x] Asset research: Poly Haven CC0 (forest HDRI, ground/bark PBR, boulder/stump/mossy rock models); ambientCG CC0 textures. See ASSETS.md.
- [x] Scene build script: procedural detailed hunter + monster, forest, fog, particles, animation, camera (scripts/build_scene.py)
- [x] Render workflow prepared: render-film.yml (12 matrix chunks x 30 frames + assembly job) — READY for parent to add as .github/workflows/render-film.yml and dispatch
- [x] Test frame validation + benchmark (frames 24/110/175/340 visually QC'd, fixes applied)
- [x] Push project to repo monster-hunt/ (scripts, workflow YAML, README, ASSETS, PROGRESS)
- [ ] Dispatch Actions render (360 frames) — WAITING: parent adds render-film.yml to .github/workflows/ via browser and dispatches with defaults 1280x720 / 32 samples
- [ ] Assemble + QC final MP4

## Render decision (to finalize after benchmark)
Target 1920x1080 Cycles is likely too slow on 4-CPU runners for 360 frames;
workflow defaults 1280x720, 64 adaptive samples, OIDN denoise, motion blur, DOF.
12 parallel chunks x 30 frames. Inputs allow overriding resolution/samples at dispatch.

## Notes
- Final frames render on GitHub Actions per Mike; local only for build/validate/benchmark.
- Muse's GitHub app cannot write .github/workflows/*; parent adds render-film.yml via browser.

## Benchmarks (local VM, 4 vCPU shared)
- Scene build: ~23s, 853 objects, render peak RAM ~690MB.
- Frame 110, 640x360, 16 samples: 26.1s.
- Frame 110, 1280x720, 32 samples (pre-optimization): 186.4s.
- 1920x1080 would be ~2.25x the 720p cost (~7 min/frame local) — not viable for 360 frames.
- Decision: render 1280x720, 32 adaptive samples (threshold 0.07), OIDN denoise,
  motion blur + DOF, 12 Actions matrix chunks x 30 frames. Runner CPUs are
  dedicated 4-core (vs shared local), so per-chunk wall time should be well
  under the local extrapolation. Workflow inputs allow 1080p override.
- Visual QC frame 110: composition/scale work; fixes applied (hunter facing,
  scale bump, lighting/exposure, canopy, bone/steel tones) before final render.

## DIRECTION CHANGE 2026-12-31 (Mike)
Procedural hunter/monster REJECTED. All procedural production/rendering halted.
New mandate: real pre-existing professionally modelled hunter + monster assets only,
verified (source URL, preview, format, licence, geometry/rig inspection) before any
scene production. Research in assets-research/. Audio + CC0 environment assets retained.

## DOWNLOAD REQUESTS (for parent browser, Sketchfab signed in as alikhanpkff)
Mike authorised more downloads. Please download GLB (preferred) / glTF for each,
save into ~/workspace/monster-hunt/assets/extra/ with clear filenames:
1. Scots Pine — Stuffin3D.com (@noobozkurt), CC0, ~22k tris, 2K PBR — forest trees (replace cartoon canopy trees)
   https://sketchfab.com/3d-models/scots-pine-3b1108a802d146f29e6fdb6d85af6515
2. Scots Pine Low Poly — Stuffin3D.com, CC0, ~30k tris, 2K PBR alpha foliage — tree variety
   https://sketchfab.com/3d-models/scots-pine-low-poly-a2b4fc5e884d44519775ecb2bfd90d6d
3. Stone Arch Pillars - Ruins — Unreal Designer (@unrealdesigner.ig), CC BY, 131k tris — background ruins framing
   https://sketchfab.com/3d-models/stone-arch-pillars-ruins-a1a8e633c9aa40c08b4d2a0631ac61d2
4. Stone ruins pack — Fr1azor (@Skyfi89023), CC BY, 99k tris, hand-sculpted column/rocks/statue — set dressing
   https://sketchfab.com/3d-models/stone-ruins-pack-bbe3a246333745feb57b0a7f90905875
5. Frost Wyvern — Mina S. (@minaskagseth), CC BY, 17.5k tris, rigged — background second creature silhouette in fog
   https://sketchfab.com/3d-models/frost-wyvern-model-6135eaf8acb24099900dd9d3abb5d078
6. Dragon skeleton low-poly — SawWinHtike, CC BY, 32.8k tris, rigged — fallen dragon bones prop in clearing
   https://sketchfab.com/3d-models/dragon-skeleton-low-poly-195861853eba45e3a7d499a532cb93be
7. Claymore & Crusader Shield — extr3_me, CC BY, 7.6k tris — battlefield prop stuck in ground
   https://sketchfab.com/3d-models/laymore-crusader-shield-912a2eeb752a457c8b877e59599049b7
Note: Poly Haven fir/pine trees rejected (7.8M+ tris, 400MB+ — render budget).
Scene build continues with hero pair + CC0 env meanwhile; extras integrated only if verified + budget allows.

## HERO PRODUCTION RESUMED 2026-12-31
- Hero assets acquired/verified: Forgotten Knight (223,791 polys, 71 bones) + Zagmatorah dragon (38,458 polys, 113 bones), both CC BY. See ASSETS.md.
- New scene: scripts/build_scene_hero.py imports hero GLBs, rig animation (knight brace/dodge-roll/sword-raise; dragon approach/landing/roar jaw+neck/wings/tail/lunge), CC0 forest/fog/particles, continuous camera, DOF/motion blur/compositor grade.
- Test frames QC'd at 640x360/8spp: f24 knight in forest, f120 dragon reveal, f186 dodge roll + dragon rearing, f348 finale side-profile sword raise vs roaring dragon. Fixes applied: dragon scale 3.6 (~11.5m), neck roar sign, roll hop, wing range, fog/moon/rim balance, finale camera.
- Extra models: auto-placement code ready for assets/extra/*.glb (pine scatter, ruins, bg wyvern flyby, skeleton/claymore props) pending DOWNLOAD REQUESTS above.
- Workflow updated: hero GLBs fetched from GitHub Release `hero-assets-v1`; samples default 24 pending 720p benchmark.

- Benchmark hero scene frame 184: 1280x720, 32 adaptive samples = 200.6s render local (shared 4vCPU, peak RAM ~1.96GB). Decision: 1280x720, 24 samples (~150s/frame local est.), 18 Actions chunks x 20 frames (~50min/chunk local extrapolation, runners dedicated so likely less). 1080p would be ~2.25x (~5.6min/frame at 24spp local) — not sane. Workflow defaults updated.

## EXTRAS INTEGRATED 2026-12-31 — DISPATCH READY
- All 7 extras downloaded, verified in Blender (polys/bones/images in ASSETS.md).
- Pine zips: GLBs already embed textures (verified bufferView images); extracted
  to extra-pine.glb / extra-pine-lowpoly.glb.
- Original extras totalled 219MB with 2K-4K textures and OOM-killed local scene
  build (6GB cap). Shipped extras are max-1024px texture re-exports (same
  geometry/rigs), 34MB total, self-contained GLBs in assets/extra/.
  Originals preserved in assets/extra-originals/.
- Placement fixes: pines alternate variants at 8 spots as linked duplicates
  (shared mesh/textures); arch ruins scaled 4.2m/moved back (was 26m wide);
  claymore 1.05m/sunk; skeleton bundled 62x62m display plane stripped at import.
- QC frames f24/f120/f186/f348 at 640x360/8spp visually checked: knight/dragon
  read well, pines/ruins frame the clearing, skeleton ribs + shield props
  grounded, no floating/clipping glaring issues. Wyvern is a fog background
  flyby (not prominent in QC frames, by design).
- QC render times local: 16-28s/frame at 640x360/8spp. Final settings stand:
  1280x720, 24 adaptive samples, 18 Actions chunks x 20 frames.
- monster-hunt.blend re-saved with extras (278MB, local only).
- DISPATCH: parent creates release `hero-assets-v1`, uploads 9 GLBs
  (2 hero + 7 extra, exact list in final report), adds render-film.yml as
  .github/workflows/render-film.yml, dispatches defaults 1280/720/24.
