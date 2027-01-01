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

echo "=== resolve send.now via headless browser ==="
pip install -q playwright
python3 -m playwright install --with-deps chromium >/dev/null 2>&1 || python3 -m playwright install chromium
cat > resolve_browser.py <<'PYEOF'
import asyncio, json, sys
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False, args=["--no-sandbox"])
        ctx = await browser.new_context(accept_downloads=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
        page = await ctx.new_page()
        found = []
        def on_req(req):
            u = req.url
            if any(k in u for k in [".mkv", "sendcdn", "datatransfer", "/d/"]):
                found.append(u); print("REQ", u[:160], flush=True)
        page.on("request", on_req)
        await page.goto("https://send.now/ikmej2wnztzf", wait_until="domcontentloaded", timeout=60000)
        for i in range(30):
            await page.wait_for_timeout(2000)
            title = await page.title()
            print(i, title, page.url, flush=True)
            if "moment" not in title.lower():
                break
        print("TEXT", (await page.inner_text("body"))[:800].replace("\n"," | "), flush=True)
        # click download-ish buttons repeatedly
        for attempt in range(6):
            if found:
                break
            clicked = False
            for sel in ["text=Download Original", "button:has-text('Download')", "a:has-text('Download')", "input[type=submit]"]:
                try:
                    loc = page.locator(sel).first
                    if await loc.count() and await loc.is_visible():
                        print("CLICK", sel, flush=True)
                        try:
                            async with page.expect_download(timeout=15000) as dl:
                                await loc.click()
                            download = await dl.value
                            print("DOWNLOAD_URL", download.url[:200], flush=True)
                            found.append(download.url)
                            await download.cancel()
                        except Exception as e:
                            print("click no download:", str(e)[:200], flush=True)
                        clicked = True
                        break
                except Exception as e:
                    print("sel err", sel, str(e)[:120], flush=True)
            await page.wait_for_timeout(5000)
            print("after click title", await page.title(), flush=True)
            print("TEXT", (await page.inner_text("body"))[:500].replace("\n"," | "), flush=True)
            if not clicked:
                break
        cookies = await ctx.cookies()
        with open("browser-cookies.json","w") as f: json.dump(cookies,f)
        # write netscape cookies for aria2/curl
        with open("cookies.txt","w") as f:
            for c in cookies:
                f.write(f"{c['domain']}\tTRUE\t{c['path']}\t{'TRUE' if c['secure'] else 'FALSE'}\t{int(c['expires']) if c['expires']>0 else 0}\t{c['name']}\t{c['value']}\n")
        direct = next((u for u in found if ".mkv" in u or "sendcdn" in u or "datatransfer" in u), "")
        open("direct.txt","w").write(direct)
        print("DIRECT_HOST", direct.split("/")[2] if direct else "NONE", flush=True)
        await browser.close()
        sys.exit(0 if direct else 2)

asyncio.run(main())
PYEOF
xvfb-run -a python3 resolve_browser.py || true
DIRECT=$(cat direct.txt 2>/dev/null || true)
echo "direct host: $(echo "$DIRECT" | sed -E 's#https?://([^/]+)/.*#\1#')"
[ -n "$DIRECT" ] || { echo "ERROR browser resolve failed"; exit 1; }
echo "=== download movie ==="
time aria2c -x 16 -s 16 -k 4M --file-allocation=none --user-agent="$UA" --referer="https://send.now/" --load-cookies=cookies.txt -o movie.mkv "$DIRECT"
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
