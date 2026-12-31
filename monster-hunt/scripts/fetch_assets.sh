#!/usr/bin/env bash
# Fetch CC0 assets from Poly Haven (documented in ASSETS.md). Idempotent.
set -euo pipefail
cd "$(dirname "$0")/.."
DL=assets/downloads/polyhaven
mkdir -p "$DL/forest_ground_04" "$DL/pine_bark" "$DL/boulder_01/textures" "$DL/tree_stump_01/textures" "$DL/mossy_rock/textures"
base=https://dl.polyhaven.org/file/ph-assets
dl() { [ -s "$2" ] || curl -sL --retry 3 -o "$2" "$1"; }
dl "$base/HDRIs/hdr/2k/dark_autumn_forest_2k.hdr" "$DL/dark_autumn_forest_2k.hdr" || true
for t in diff nor_gl rough ao disp; do
  dl "$base/Textures/jpg/2k/forest_ground_04/forest_ground_04_${t}_2k.jpg" "$DL/forest_ground_04/forest_ground_04_${t}_2k.jpg" || true
done
for t in diff nor_gl rough ao; do
  dl "$base/Textures/jpg/2k/pine_bark/pine_bark_${t}_2k.jpg" "$DL/pine_bark/pine_bark_${t}_2k.jpg" || true
done
for m in boulder_01 tree_stump_01 mossy_rock; do
  dl "$base/Models/gltf/2k/${m}/${m}_2k.gltf" "$DL/${m}/${m}_2k.gltf" || true
  dl "$base/Models/gltf/2k/${m}/${m}.bin" "$DL/${m}/${m}.bin" || true
  for t in diff nor_gl arm; do
    dl "$base/Models/jpg/2k/${m}/${m}_${t}_2k.jpg" "$DL/${m}/textures/${m}_${t}_2k.jpg" || true
  done
done
echo "Assets present:"; find assets/downloads -type f | sort
