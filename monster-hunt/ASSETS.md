# Assets — sources & licenses

## Hero models (real, professionally modelled — used in film)
- **Hunter: "The Forgotten Knight" by dark_igorek** — https://sketchfab.com/3d-models/the-forgotten-knight-d14eb14d83bd4e7ba7cbe443d76a10fd — **CC Attribution**. GLB 2k textures, 84MB. Verified in Blender: 17 meshes, 153,765 verts, 223,791 polys, 71-bone armature, 10 materials, 22 images, no actions. Local: `assets/hero/the_forgotten_knight.glb`. Credit required.
- **Monster: "Zagmatorah - An Ancient Dragon" by Seth Santos** — https://sketchfab.com/3d-models/zagmatorah-an-ancient-dragon-19ad6f2e9d384159a6f686115aebf7a0 — **CC Attribution**. GLB 4k textures, 70MB. Verified: 4 meshes, 22,422 verts, 38,458 polys, 113-bone armature, 3 materials, 9 images, 1 action (LandingPose). Local: `assets/hero/zagmatorah_ancient_dragon.glb`. Credit required.
- Environment: Poly Haven CC0 dark_autumn_forest HDRI, forest_ground_04 + pine_bark PBR, tree_stump_01 model (fetched in-workflow). Forest/rocks/fog/particles are scene dressing in scripts/build_scene_hero.py. Soundtrack original synthesis (scripts/make_audio.py).
- Extra models (downloaded from Sketchfab, verified in Blender, integrated 2026-12-31).
  Originals had 2K-4K textures (219MB total, OOM locally); shipped files in
  `assets/extra/` are texture-downscaled (max 1024px) self-contained GLB
  re-exports, same geometry/rigs, 34MB total. Originals kept in
  `assets/extra-originals/` (not used by render). Pine GLBs extracted from
  Sketchfab zips (textures already embedded in the GLB, verified).
  - **Scots Pine by Stuffin3D.com (@noobozkurt)** — https://sketchfab.com/3d-models/scots-pine-3b1108a802d146f29e6fdb6d85af6515 — **CC0**. `extra-pine.glb` 6.6MB, 21,893 polys, 3 images. Credit not required.
  - **Scots Pine Low Poly by Stuffin3D.com** — https://sketchfab.com/3d-models/scots-pine-low-poly-a2b4fc5e884d44519775ecb2bfd90d6d — **CC0**. `extra-pine-lowpoly.glb` 5.5MB, 29,902 polys, 3 images.
  - **Stone Arch Pillars - Ruins by Unreal Designer (@unrealdesigner.ig)** — https://sketchfab.com/3d-models/stone-arch-pillars-ruins-a1a8e633c9aa40c08b4d2a0631ac61d2 — **CC Attribution, credit required**. `extra-arch-ruins.glb` 7.4MB, 131,037 polys, 5 images.
  - **Stone ruins pack by Fr1azor (@Skyfi89023)** — https://sketchfab.com/3d-models/stone-ruins-pack-bbe3a246333745feb57b0a7f90905875 — **CC Attribution, credit required**. `extra-ruin-pack.glb` 4.0MB, 99,414 polys, 12 images.
  - **Frost Wyvern by Mina S. (@minaskagseth)** — https://sketchfab.com/3d-models/frost-wyvern-model-6135eaf8acb24099900dd9d3abb5d078 — **CC Attribution, credit required**. `extra-wyvern.glb` 7.8MB, 17,617 polys, 75-bone armature, 8 images. Background flyby in fog.
  - **Dragon skeleton low-poly by SawWinHtike** — https://sketchfab.com/3d-models/dragon-skeleton-low-poly-195861853eba45e3a7d499a532cb93be — **CC Attribution, credit required**. `extra-skeleton.glb` 2.2MB, 32,755 polys, no textures. Bundled 62x62m display plane stripped at import in build script.
  - **Claymore & Crusader Shield by extr3_me** — https://sketchfab.com/3d-models/laymore-crusader-shield-912a2eeb752a457c8b877e59599049b7 — **CC Attribution, credit required**. `extra-claymore.glb` 0.8MB, 7,598 polys, 6 images.

# Monster Hunt — 3D Asset Research (15s Blender dark-fantasy short)

Researched/downloaded: 2026-12-31. Download root: `assets/downloads/`
**Total downloaded: 178,282,478 bytes = 178.3 MB (170.0 MiB), 32 files — under the 300 MB cap.**
All downloaded assets are **CC0 1.0** (no attribution legally required; optional credits given below).
No paywall, login, or download protection was bypassed. Sketchfab was checked and rejected for download (account required — see below).

## Recommended use in the short

- **Lighting/background:** `dark_autumn_forest_2k.hdr` as World environment texture — dark, moody autumn forest path, ideal base grade for dark fantasy. Dim it / add fog + a moon/rim light so the low-poly characters read as silhouettes.
- **Ground/trees/rocks (realistic set):** Poly Haven `forest_ground_04`, `pine_bark` (on procedural/low-poly tree trunks), `mossy_rock`; scatter `tree_stump_01` + `boulder_01` glTF models.
- **Ground/trees/rocks (alternative set):** ambientCG `Ground037` (mossy forest ground), `Bark001` (mossy bark), `Rock064` (mossy rock) — each zip also contains a ready `.blend` material setup. Pick ONE set per surface; both are downloaded so the scene builder can A/B them.
- **Monster (rigged + animated):** Quaternius Animated Monster Pack — **Skeleton, Dragon, Bat, Slime** in `.blend`/FBX/OBJ with punch/attack/jump/flying/walk animations. Skeleton or Dragon best fits dark fantasy; Bat works for a fly-by/reveal.
- **Hunter (rigged + animated):** Quaternius Knight (idle/walk/run/roll/death, sword/shield/helmets parentable to `Palm.R`/`Head` bones) and/or RPG Characters **Ranger** (bow) / **Warrior** (sword) / Rogue. Ranger = classic monster hunter.
- **Style caveat (important):** the only license-clear, directly downloadable rigged characters found are **low-poly stylized**, while Poly Haven/ambientCG environment assets are photorealistic. For a 15s short this works if shot dark/foggy/backlit with a unified grade; it will not look photoreal. No realistic rigged hunter/monster was legitimately downloadable without an account (Sketchfab, below).

## Downloaded

| Name | URL (asset / API / direct file) | Creator | License | Attribution | Status / local path |
|---|---|---|---|---|---|
| Dark Autumn Forest HDRI 2K (.hdr, 7,537,076 B) | https://api.polyhaven.com/files/dark_autumn_forest · https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/dark_autumn_forest_2k.hdr | Dimitrios Savva (photography), Greg Zaal (processing) | CC0 1.0 (Poly Haven: all assets CC0, https://polyhaven.com/license) | Not required; optional: "Dark Autumn Forest HDRI by Dimitrios Savva & Greg Zaal, Poly Haven, CC0" | **Downloaded** `assets/downloads/polyhaven/dark_autumn_forest_2k.hdr` |
| Pine Bark PBR 2K JPG (diff/rough/nor_gl/AO/disp, 14,023,023 B) | https://api.polyhaven.com/files/pine_bark | Dimitrios Savva | CC0 1.0 | Not required | **Downloaded** `assets/downloads/polyhaven/pine_bark/` (5 maps) |
| Forest Ground 04 PBR 2K JPG (diff/rough/nor_gl/AO/disp, 15,974,277 B) | https://api.polyhaven.com/files/forest_ground_04 | Rob Tuytel, Rico Cilliers (minor adjustment) | CC0 1.0 | Not required | **Downloaded** `assets/downloads/polyhaven/forest_ground_04/` (5 maps) |
| Mossy Rock PBR 2K JPG (diff/rough/nor_gl/AO/disp, 14,672,264 B) | https://api.polyhaven.com/files/mossy_rock | Rob Tuytel | CC0 1.0 | Not required | **Downloaded** `assets/downloads/polyhaven/mossy_rock/` (5 maps) |
| Tree Stump 01 model glTF 2K (41,046 polys; .gltf+.bin+3 tex, 11,375,167 B) | https://api.polyhaven.com/files/tree_stump_01 | Rob Tuytel | CC0 1.0 | Not required | **Downloaded** `assets/downloads/polyhaven/tree_stump_01/` — import `tree_stump_01_2k.gltf` (keep `textures/` + `.bin` alongside) |
| Boulder 01 model glTF 2K (123,976 polys; .gltf+.bin+3 tex, 13,536,339 B) | https://api.polyhaven.com/files/boulder_01 | Rico Cilliers | CC0 1.0 | Not required | **Downloaded** `assets/downloads/polyhaven/boulder_01/` — import `boulder_01_2k.gltf`. Decimate if scattering many copies |
| Bark 001 PBR 2K-JPG zip (18,138,376 B; mossy bark; Color/Rough/NormalGL+DX/Disp + .blend/.mtlx/.usdc) | https://ambientcg.com/api/v3/assets?id=Bark001&include=downloads · https://ambientcg.com/get?file=Bark001_2K-JPG.zip | ambientCG | CC0 1.0 (all ambientCG assets CC0; credit optional) | Not required; optional: "Bark 001 from ambientCG.com, CC0" | **Downloaded** `assets/downloads/ambientcg/Bark001_2K-JPG.zip` (zip integrity verified) |
| Ground 037 PBR 2K-JPG zip (37,874,033 B; mossy/damp forest ground; Color/Rough/NormalGL+DX/AO/Disp + .blend) | https://ambientcg.com/api/v3/assets?id=Ground037&include=downloads · https://ambientcg.com/get?file=Ground037_2K-JPG.zip | ambientCG | CC0 1.0 | Not required; optional: "Ground 037 from ambientCG.com, CC0" | **Downloaded** `assets/downloads/ambientcg/Ground037_2K-JPG.zip` (verified) |
| Rock 064 PBR 2K-JPG zip (28,438,777 B; mossy forest rock; Color/Rough/NormalGL+DX/AO/Disp + .blend) | https://ambientcg.com/api/v3/assets?id=Rock064&include=downloads · https://ambientcg.com/get?file=Rock064_2K-JPG.zip | ambientCG | CC0 1.0 | Not required; optional: "Rock 064 from ambientCG.com, CC0" | **Downloaded** `assets/downloads/ambientcg/Rock064_2K-JPG.zip` (verified) |
| LowPoly Animated Monsters (1,408,836 B zip; Skeleton/Dragon/Bat/Slime, .blend+FBX+OBJ, attack/walk/flying/etc.) | https://opengameart.org/content/lowpoly-animated-monsters · file: https://opengameart.org/sites/default/files/Animated%20Monster%20Pack%20by%20%40Quaternius.zip | quaternius (Quaternius) | CC0 1.0 — stated on OpenGameArt page **and** in `License.txt` inside the zip | Not required; optional: "Animated Monsters by Quaternius" | **Downloaded** `assets/downloads/opengameart/Animated_Monster_Pack_by_Quaternius.zip` (verified, contents listed) |
| LowPoly Animated Knight (2,452,181 B zip; rigged knight + sword/katana/club/helmets/shoulder pads, idle/walk/run/roll/death) | https://opengameart.org/content/lowpoly-animated-knight · file: https://opengameart.org/sites/default/files/Knight%20Character%20by%20%40Quaternius.zip | quaternius (Quaternius) | CC0 — stated on OpenGameArt page (no License.txt inside this zip) | Not required; optional: "Knight Character by Quaternius" | **Downloaded** `assets/downloads/opengameart/Knight_Character_by_Quaternius.zip` (verified) — hunter option A |
| LowPoly RPG Characters (12,852,133 B zip; 6 rigged/animated/textured: Ranger, Warrior, Rogue, Wizard, Monk, Cleric + weapons, .blend+FBX+OBJ) | https://opengameart.org/content/lowpoly-rpg-characters · file: https://opengameart.org/sites/default/files/rpg_characters_-_nov_2020.zip | quaternius (Quaternius) | CC0 1.0 — OpenGameArt page **and** `License.txt` inside zip | Not required; optional: "RPG Characters by Quaternius" | **Downloaded** `assets/downloads/opengameart/rpg_characters_-_nov_2020.zip` (verified) — hunter option B (Ranger) |

Note on Quaternius licensing: Quaternius's own site now uses a custom "Quaternius Asset License" for new downloads (commercial use OK, no credit, but no redistributing the raw assets). The three packs above were taken from OpenGameArt, where they are listed CC0, and two zips contain a CC0 `License.txt`. Use them in the film freely; to be safe, don't redistribute the raw packs themselves.

## Considered and rejected

| Name | URL | Creator | License | Attribution | Reason rejected |
|---|---|---|---|---|---|
| Mossy Forest HDRI (Poly Haven) | https://api.polyhaven.com/files/mossy_forest | Greg Zaal | CC0 1.0 | Not required | Good but brighter/greener morning light; Dark Autumn Forest is moodier for dark fantasy. Easy fallback (2K .hdr ≈7.6 MB) if a brighter scene is wanted |
| Misty Pines HDRI (Poly Haven) | https://api.polyhaven.com/assets?t=hdris (id `misty_pines`) | Greg Zaal | CC0 1.0 | Not required | Also suitable; rejected only to keep one HDRI / small set |
| Forest Slope HDRI (Poly Haven) | https://3dcghub.com/cc0/hdris-skies/polyhaven-forest-slope/ | Andreas Mischok | CC0 1.0 | Not required | Summer/daylight look, less dark-fantasy than chosen HDRI |
| Bark Brown 01 texture (Poly Haven) | https://api.polyhaven.com/assets?t=textures (id `bark_brown_01`) | Rob Tuytel | CC0 1.0 | Not required | Pine Bark (pine-forest collection) fits the scene better; avoid duplicate bark sets |
| Rock 01 texture (Poly Haven) | https://api.polyhaven.com/files/rock_01 | Rob Tuytel | CC0 1.0 | Not required | Mossy Rock fits a damp forest better than plain rock |
| Tree Small 02 model (Poly Haven) | https://api.polyhaven.com/assets?t=models (id `tree_small_02`) | Rico Cilliers | CC0 1.0 | Not required | 4,652,585 polys — far too heavy to scatter for a 15s short; use bark-textured procedural trunks + stump instead |
| Tree Stump 02 model (Poly Haven) | https://api.polyhaven.com/assets?t=models (id `tree_stump_02`) | Rob Tuytel | CC0 1.0 | Not required | Duplicate of Stump 01 at higher polycount (62,345); one stump is enough, vary by rotation/scale |
| Stone 01 model (Poly Haven) | https://api.polyhaven.com/files/stone_01 | Dario Barresi, Rico Cilliers | CC0 1.0 | Not required | Boulder 01 already covers the rock-prop need |
| Bark 005 / Bark 012 / Bark 014 (ambientCG) | https://voyager.so/vault/assets/voyager/bark005 (etc.) | ambientCG | CC0 1.0 | Not required | Bark001 (mossy) chosen; extra bark sets would bloat the download |
| Rock 030 / Rock 053 / Rock 024 (ambientCG) | https://voyager.so/vault/assets/voyager/rock030 (etc.) | ambientCG | CC0 1.0 | Not required | Rock064 is explicitly mossy/forest-tagged; others are generic weathered rock |
| Textured Cute Monster Pack (OpenGameArt) | https://opengameart.org/content/textured-cute-monster-pack | quaternius | CC0 | Not required | 21 *cute* monsters (crab/penguin/mushroom/bee) — wrong tone for dark fantasy |
| simple 3d rigged character with animation (OpenGameArt) | https://opengameart.org/content/simple-3d-rigged-character-with-animation | interglactic | CC0 | Not required | Very simple generic character (idle/walk/jump); Knight/Ranger are far better hunter fits |
| Monster Mutant Grunt for FPS game (OpenGameArt) | https://opengameart.org/content/monster-mutant-grunt-for-fps-game | Nmn | CC0 | Not required (credit appreciated by author) | 2D sprite (PNG), not a rigged 3D model — unusable as the Blender monster |
| Gilla – Skull3 rigged animated monster (Sketchfab) | https://sketchfab.com/3d-models/gilla-skull3-rigged-animated-monster-dfa44dc5279745e4abafd7f1fb6495ad | stripes (@stripesvr) | CC Attribution (CC BY) | **Required** if used | Genuinely good horror monster (skinned rig, Idle/Walk/Run/Kill/Pry), but Sketchfab downloads require an authenticated Sketchfab account (official Download API docs: "Downloading models requires users to be authenticated with a Sketchfab account", https://sketchfab.com/developers/download-api/guidelines). Not downloaded — no account/bypass. If Mike signs in with his own free Sketchfab account, this is the top upgrade pick; credit stripes + Sketchfab + CC BY |
| Mutant Grunt (Sketchfab) | https://sketchfab.com/3d-models/mutant-grunt-532d7a02a5e24248831871ea42549a80 | Luka.Aleksic (design by Nmn) | CC Attribution (page also carries a NoAI tag) | **Required** if used | Same Sketchfab account gate; also NoAI restriction makes it a poor fit for an AI-assisted pipeline |

## Sources / method

- Poly Haven public API (`https://api.polyhaven.com/assets`, `/files/<id>`, with a descriptive User-Agent; no scraping of polyhaven.com HTML). License: https://polyhaven.com/license — all HDRIs/textures/models CC0, commercial use OK, no credit required.
- ambientCG API v3 (`https://ambientcg.com/api/v3/assets?id=…&include=downloads`, no key for public assets). License: all assets CC0 1.0, credit optional.
- OpenGameArt asset pages read via browser; files downloaded from their official `opengameart.org/sites/default/files/…` URLs exactly as listed on those pages. Licenses are per-asset on OGA — only CC0 items were taken (CC-BY-SA/GPL items were not considered for download).
- Sketchfab: searched and read model pages + official download docs only; nothing downloaded, no login attempted.
- Zip integrity (`testzip`) verified for all 6 zips; glTF `.bin`/texture includes downloaded alongside each `.gltf`.
