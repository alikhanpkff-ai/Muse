#!/usr/bin/env bash
set -euo pipefail
mkdir -p output
{
  echo "=== Benchmark ==="
  echo "Date (UTC): $(date -u +%FT%TZ)"
  echo "CPU cores: $(nproc)"
  lscpu | grep -E "Model name|^CPU\(s\):" || true
  free -h
  df -h .
  python3 --version
  node --version || true
  echo
  echo "Quick CPU test (sum of squares to 20M)..."
  time python3 -c "print(sum(i*i for i in range(20000000)))"
} | tee output/benchmark.txt
