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

echo "=== resolve send.now via tor ==="
sudo apt-get update -qq >/dev/null 2>&1; sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq tor >/dev/null 2>&1
sudo service tor start || tor --runasdaemon 1 || true
sleep 12
SOCKS="--socks5-hostname 127.0.0.1:9050"
PAGE="https://send.now/ikmej2wnztzf"; CODE="ikmej2wnztzf"
for attempt in 1 2 3 4 5; do
  curl -s --max-time 60 $SOCKS -c cookies.txt -A "$UA" "$PAGE" -o page.html -w "page %{http_code} %{size_download}\n" || true
  grep -o -i '<title>[^<]*</title>' page.html | head -1 || true
  RAND=$(grep -o -E 'name="rand"[^>]*value="[^"]*"' page.html | head -1 | sed -E 's/.*value="([^"]*)".*/\1/' || true)
  echo "attempt $attempt rand len ${#RAND}"
  [ -n "$RAND" ] && break
  sleep 8
done
sleep 6
curl -s --max-time 120 $SOCKS -b cookies.txt -c cookies.txt -A "$UA" -e "$PAGE" \
  --data-urlencode "op=download2" --data-urlencode "id=$CODE" \
  --data-urlencode "rand=$RAND" --data-urlencode "referer=" \
  --data-urlencode "method_free=" --data-urlencode "method_premium=" \
  -D post-headers.txt -o post-body.bin "$PAGE" || true
head -15 post-headers.txt; ls -l post-body.bin; file post-body.bin || true
grep -o -i '<title>[^<]*</title>' post-body.bin | head -1 || true
DIRECT=""
if grep -qi -E 'content-type:.*(video|octet-stream)' post-headers.txt; then
  mv post-body.bin movie.mkv
else
  DIRECT=$(grep -i '^location:' post-headers.txt | head -1 | sed -E 's/^[Ll]ocation:[[:space:]]*//' | tr -d '\r' || true)
  [ -z "$DIRECT" ] && DIRECT=$(grep -o -E 'https?://[^"'"'"'<> ]+\.(mkv|mp4)(\?[^"'"'"'<> ]*)?' post-body.bin | head -1 || true)
  [ -z "$DIRECT" ] && DIRECT=$(grep -o -E 'https?://[a-z0-9.-]*(sendcdn\.com|send\.now)/d/[^"'"'"'<> ]+' post-body.bin | head -1 || true)
  [ -z "$DIRECT" ] && DIRECT=$(grep -o -E 'https?://[^"'"'"'<> ]*datatransfer\.to[^"'"'"'<> ]*' post-body.bin | head -1 || true)
  echo "direct host: $(echo "$DIRECT" | sed -E 's#https?://([^/]+)/.*#\1#')"
fi
if [ ! -f movie.mkv ]; then
  [ -n "$DIRECT" ] || { echo "ERROR no direct link"; grep -o -i -E '(limit|captcha|wait)[^<]{0,80}' post-body.bin | head; exit 1; }
  echo "=== download movie (direct CDN, tor fallback) ==="
  if ! timeout 1800 aria2c -x 16 -s 16 -k 4M --file-allocation=none --user-agent="$UA" --referer="https://send.now/" --load-cookies=cookies.txt -o movie.mkv "$DIRECT"; then
    echo "direct failed/slow, trying via tor"
    rm -f movie.mkv
    time curl -L --fail $SOCKS -A "$UA" -e "https://send.now/" -b cookies.txt -o movie.mkv "$DIRECT"
  fi
fi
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
