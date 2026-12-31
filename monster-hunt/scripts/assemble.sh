#!/usr/bin/env bash
# Assemble frames + soundtrack into final 15s 24fps H.264 MP4 with cinematic grade.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p final
count=$(ls frames/frame_*.png 2>/dev/null | wc -l)
echo "Frames found: $count"
[ "$count" -ge 360 ] || { echo "ERROR: expected 360 frames"; exit 1; }
ffmpeg -y -framerate 24 -start_number 1 -i frames/frame_%04d.png \
  -i assets/audio/soundtrack.wav \
  -vf "eq=contrast=1.06:saturation=1.08:gamma=0.98,vignette=PI/5,format=yuv420p" \
  -c:v libx264 -preset slow -crf 17 -r 24 -frames:v 360 \
  -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart \
  final/monster-hunt.mp4
ffmpeg -y -ss 13 -i final/monster-hunt.mp4 -frames:v 1 -q:v 3 final/poster.jpg
ffprobe -v error -show_entries format=duration -show_entries stream=codec_name,width,height,r_frame_rate \
  -of default=noprint_wrappers=1 final/monster-hunt.mp4
