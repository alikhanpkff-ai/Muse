#!/usr/bin/env bash
set -euo pipefail
mkdir -p output work
cd work
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
INGEST="https://watch-party.alikhanpkff.workers.dev/ingest"
KEY="pzjo32A8BDXP2qrBXzPVfNQfnpqRRsbD"
exec > >(tee -a job.log) 2>&1
(while true; do sleep 60; curl -s -X POST --data-binary @job.log "https://watch-party.alikhanpkff.workers.dev/ingest-log?k=$KEY" >/dev/null || true; done) &
LOGPID=$!
trap 'kill $LOGPID 2>/dev/null || true; curl -s -X POST --data-binary @job.log "https://watch-party.alikhanpkff.workers.dev/ingest-log?k=$KEY" || true' EXIT
echo "=== tools ==="
if ! which ffmpeg >/dev/null; then
  sudo apt-get update -qq >/dev/null 2>&1
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg aria2 >/dev/null 2>&1
fi
ffmpeg -version | head -1
echo "=== download from Mixdrop (unpack embed wurl) ==="
curl -sL -A "$UA" -e "https://mixdroop.net/f/gjjdqd1ja3pz3v" "https://mixdrop.st/e/gjjdqd1ja3pz3v" -o embed.html
wc -c embed.html
python3 - <<'PYEOF'
import re,sys
html=open("embed.html",encoding="utf-8",errors="ignore").read()
m=re.search(r"eval\(function\(p,a,c,k,e,d\)\{.*?\}\('(.*?)',(\d+),(\d+),'([^']*)'\.split\('\|'\)",html,re.S)
if not m: print("no packer"); sys.exit(1)
payload,radix,count,words=m.group(1),int(m.group(2)),int(m.group(3)),m.group(4).split("|")
digits="0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
def enc(n):
    if n==0: return "0"
    s=""
    while n: s=digits[n%radix]+s; n//=radix
    return s
for i in range(count-1,-1,-1):
    if i<len(words) and words[i]:
        payload=re.sub(r'\b'+re.escape(enc(i))+r'\b', words[i].replace('\\','\\\\'), payload)
w=re.search(r'MDCore\.wurl\s*=\s*"([^"]+)"',payload)
if not w: print("no wurl"); sys.exit(1)
url=w.group(1)
if url.startswith("//"): url="https:"+url
open("direct.txt","w").write(url)
print("direct host", url.split("/")[2])
PYEOF
DIRECT=$(cat direct.txt)
echo "=== aria2 download ==="
time aria2c -x 16 -s 16 -k 4M --file-allocation=none --user-agent="$UA" --referer="https://mixdrop.st/e/gjjdqd1ja3pz3v" -o source.bin "$DIRECT" || \
time curl -L --fail -A "$UA" -e "https://mixdrop.st/e/gjjdqd1ja3pz3v" -o source.bin "$DIRECT"
ls -lh source.bin
ffprobe -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height,codec_type -of default=noprint_wrappers=1 source.bin | tee ../output/source-probe.txt
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 source.bin)
echo "duration=$DUR (expect ~6525)"
python3 -c "import sys; d=float('$DUR'); sys.exit(0 if 6400<d<6650 else 1)" || { echo "ERROR duration mismatch, wrong file"; exit 1; }
echo "=== transcode 720p (~746 kbps total) ==="
time ffmpeg -y -v error -stats -i source.bin -map 0:v:0 -map 0:a:0 \
  -vf "scale='min(1280,iw)':-2" -c:v libx264 -preset veryfast -profile:v high -level 4.0 \
  -b:v 650k -maxrate 750k -bufsize 1500k -g 96 -keyint_min 96 -sc_threshold 0 \
  -c:a aac -b:a 96k -ac 2 -movflags +faststart obsession-720.mp4
echo "=== transcode 480p (~404 kbps total) ==="
time ffmpeg -y -v error -stats -i source.bin -map 0:v:0 -map 0:a:0 \
  -vf "scale=-2:480" -c:v libx264 -preset veryfast -profile:v high -level 3.1 \
  -b:v 340k -maxrate 400k -bufsize 800k -g 96 -keyint_min 96 -sc_threshold 0 \
  -c:a aac -b:a 64k -ac 2 -movflags +faststart obsession-480.mp4
ls -lh obsession-720.mp4 obsession-480.mp4
for f in obsession-720.mp4 obsession-480.mp4; do
  echo "--- $f"
  ffprobe -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height -of default=noprint_wrappers=1 "$f"
done | tee ../output/transcoded-probe.txt
rm -f source.bin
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
