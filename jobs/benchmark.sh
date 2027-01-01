#!/usr/bin/env bash
# One-off: download Mike's Obsession upload from send.now, transcode to
# low-bitrate web MP4s, upload chunks to watch-party Worker KV ingest.
# Ingest key is single-purpose + expires; endpoint removed after upload.
set -euo pipefail
mkdir -p output work
cd work
PAGE="https://send.now/ikmej2wnztzf"
CODE="ikmej2wnztzf"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
INGEST="https://watch-party.alikhanpkff.workers.dev/ingest"
KEY="-_7jtV-jdd9qMpoYVZcdnhm-r65T_jMh"

echo "=== tools ==="
exec > >(tee -a job.log) 2>&1
trap 'curl -s -X POST --data-binary @job.log "https://watch-party.alikhanpkff.workers.dev/ingest-log?k=$KEY" || true' EXIT
which ffmpeg ffprobe curl python3 || true
if ! which ffmpeg >/dev/null || ! which aria2c >/dev/null; then
  sudo apt-get update -qq >/dev/null 2>&1 && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg aria2 >/dev/null 2>&1
fi
ffmpeg -version | head -1
which aria2c || true

echo "=== download via watch-party worker proxy (send.now blocks runner IP) ==="
STREAM="https://watch-party.alikhanpkff.workers.dev/stream?url=https%3A%2F%2Fsend.now%2Fikmej2wnztzf&fresh=1"
curl -s "https://watch-party.alikhanpkff.workers.dev/resolve?url=https%3A%2F%2Fsend.now%2Fikmej2wnztzf&fresh=1" | head -c 2000; echo
curl -s -D - -o /tmp/probe.bin -H "Range: bytes=0-1048575" "$STREAM" | head -20
ls -l /tmp/probe.bin; file /tmp/probe.bin || true
if [ "$(stat -c%s /tmp/probe.bin)" -lt 100000 ]; then echo "ERROR proxy probe failed"; cat /tmp/probe.bin; exit 1; fi
time aria2c -x 16 -s 16 -k 4M --file-allocation=none -o movie.mkv "$STREAM"
ls -lh movie.mkv
ffprobe -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height,codec_type -of default=noprint_wrappers=1 movie.mkv | tee ../output/source-probe.txt

echo "=== transcode 720p (~746 kbps total) ==="
time ffmpeg -y -v error -stats -i movie.mkv -map 0:v:0 -map 0:a:0 \
  -vf "scale='min(1280,iw)':-2" -c:v libx264 -preset fast -profile:v high -level 4.0 \
  -b:v 650k -maxrate 750k -bufsize 1500k -g 96 -keyint_min 96 -sc_threshold 0 \
  -c:a aac -b:a 96k -ac 2 -movflags +faststart obsession-720.mp4
echo "=== transcode 480p (~404 kbps total) ==="
time ffmpeg -y -v error -stats -i movie.mkv -map 0:v:0 -map 0:a:0 \
  -vf "scale=-2:480" -c:v libx264 -preset fast -profile:v high -level 3.1 \
  -b:v 340k -maxrate 400k -bufsize 800k -g 96 -keyint_min 96 -sc_threshold 0 \
  -c:a aac -b:a 64k -ac 2 -movflags +faststart obsession-480.mp4
ls -lh obsession-720.mp4 obsession-480.mp4
for f in obsession-720.mp4 obsession-480.mp4; do
  echo "--- $f"
  ffprobe -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height -of default=noprint_wrappers=1 "$f"
done | tee ../output/transcoded-probe.txt
rm -f movie.mkv

echo "=== upload chunks to KV ingest ==="
CHUNK=16777216
python3 - <<'PY' > manifest.json
import json, os
m = {}
for q in ("720", "480"):
    size = os.path.getsize(f"obsession-{q}.mp4")
    m[q] = {"size": size, "chunkSize": 16777216, "chunks": (size + 16777215) // 16777216}
print(json.dumps(m))
PY
cat manifest.json
for q in 720 480; do
  split -b $CHUNK -d -a 4 "obsession-$q.mp4" "chunk-$q-"
  for c in chunk-$q-*; do
    idx=$(echo "$c" | sed -E 's/.*-0*([0-9]+)$/\1/')
    echo "upload $q chunk $idx ($(stat -c%s "$c") bytes)"
    ok=0
    for try in 1 2 3 4; do
      resp=$(curl -s --fail -X POST --data-binary @"$c" "$INGEST?k=$KEY&file=$q&idx=$idx" || echo FAIL)
      echo "  try $try: $resp"
      case "$resp" in *'"ok":true'*) ok=1; break;; esac
      sleep 5
    done
    [ "$ok" = 1 ] || { echo "ERROR upload failed $c"; exit 1; }
    rm -f "$c"
  done
done
curl -s --fail -X POST -H 'content-type: application/json' --data-binary @manifest.json \
  "https://watch-party.alikhanpkff.workers.dev/ingest-manifest?k=$KEY"
echo
cp manifest.json ../output/manifest.json
echo "=== DONE ==="
