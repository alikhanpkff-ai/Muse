#!/usr/bin/env bash
set -uo pipefail
mkdir -p output work; cd work
exec > >(tee -a job.log) 2>&1
KEY="-_7jtV-jdd9qMpoYVZcdnhm-r65T_jMh"
trap 'curl -s -X POST --data-binary @job.log "https://watch-party.alikhanpkff.workers.dev/ingest-log?k=$KEY" || true' EXIT
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
echo "ipv6:"; curl -6 -s --max-time 20 -A "$UA" https://send.now/ikmej2wnztzf -o v6.html -w "%{http_code} %{size_download}\n" || echo v6fail
grep -o -i '<title>[^<]*</title>' v6.html 2>/dev/null | head -1
echo "install tor"
sudo apt-get update -qq >/dev/null 2>&1; sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq tor >/dev/null 2>&1
sudo service tor start || tor --runasdaemon 1 || true
sleep 15
for i in 1 2 3; do
  echo "tor try $i"
  curl -s --max-time 40 --socks5-hostname 127.0.0.1:9050 -A "$UA" https://send.now/ikmej2wnztzf -o tor.html -w "%{http_code} %{size_download}\n" || echo torfail
  grep -o -i '<title>[^<]*</title>' tor.html 2>/dev/null | head -1
  if grep -qi "Obsession" tor.html 2>/dev/null && ! grep -qi "moment" tor.html; then echo TOR_OK; break; fi
  # new circuit
  echo -e 'AUTHENTICATE ""\r\nSIGNAL NEWNYM\r\nQUIT' | nc -w 5 127.0.0.1 9051 || true
  sleep 10
done
