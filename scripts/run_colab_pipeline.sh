#!/usr/bin/env bash
set -euo pipefail

COLAB=~/.local/bin/colab
SESSION="sarvam-bachatsetu"
REPO="/home/vm-1/projects/graph_ws/bachatsetu"

cleanup() {
  echo "[teardown] Stopping Colab session ${SESSION}..."
  "$COLAB" --auth=adc stop -s "$SESSION" || true
  "$COLAB" --auth=adc sessions || true
}
trap cleanup EXIT

echo "[1/5] Allocating session (${SESSION})..."
if "$COLAB" --auth=adc new -s "$SESSION" --gpu A100 --high-mem; then
  echo "Allocated A100 --high-mem"
elif "$COLAB" --auth=adc new -s "$SESSION" --gpu L4; then
  echo "Allocated L4"
elif "$COLAB" --auth=adc new -s "$SESSION" --gpu T4 --high-mem; then
  echo "Allocated T4 --high-mem"
else
  "$COLAB" --auth=adc new -s "$SESSION" --high-mem
  echo "Allocated High-RAM Colab runtime"
fi

echo "[2/5] Uploading canonical parser, builder script, and myScheme-4693 catalog + vectors..."
"$COLAB" --auth=adc upload -s "$SESSION" "$REPO/bachatsetu/pharma_canonical.py" /content/pharma_canonical.py
"$COLAB" --auth=adc upload -s "$SESSION" "$REPO/scripts/colab_build_bachatsetu_kg.py" /content/colab_build_bachatsetu_kg.py
"$COLAB" --auth=adc upload -s "$SESSION" /home/vm-1/projects/graph_ws/bharatgen-embeddathon-2026/data/india_4k_catalog.json.gz /content/india_4k_catalog.json.gz
"$COLAB" --auth=adc upload -s "$SESSION" /home/vm-1/projects/graph_ws/bharatgen-embeddathon-2026/data/india_4k_e5small_384d.npz /content/india_4k_e5small_384d.npz
"$COLAB" --auth=adc upload -s "$SESSION" /home/vm-1/projects/graph_ws/bharatgen-embeddathon-2026/data/eval_4k_queries.json /content/eval_4k_queries.json

echo "[3/5] Installing sentence-transformers and executing KG + Benchmark pipeline..."
"$COLAB" --auth=adc install -s "$SESSION" sentence-transformers
"$COLAB" --auth=adc exec --timeout 300 -s "$SESSION" -f "$REPO/scripts/colab_build_bachatsetu_kg.py"

echo "[4/5] Downloading verified artifacts..."
mkdir -p "$REPO/data" "$REPO/evaluation"
rm -f "$REPO/data/bachatsetu_pharma_kg.json.gz" \
      "$REPO/data/bachatsetu_schemes_4k.json.gz" \
      "$REPO/data/bachatsetu_vectors_384d_fp16.npz" \
      "$REPO/evaluation/bachatsetu_eval_report.json"

"$COLAB" --auth=adc download -s "$SESSION" /content/bachatsetu_work/out/bachatsetu_pharma_kg.json.gz "$REPO/data/bachatsetu_pharma_kg.json.gz"
"$COLAB" --auth=adc download -s "$SESSION" /content/bachatsetu_work/out/bachatsetu_schemes_4k.json.gz "$REPO/data/bachatsetu_schemes_4k.json.gz"
"$COLAB" --auth=adc download -s "$SESSION" /content/bachatsetu_work/out/bachatsetu_vectors_384d_fp16.npz "$REPO/data/bachatsetu_vectors_384d_fp16.npz"
"$COLAB" --auth=adc download -s "$SESSION" /content/bachatsetu_work/out/bachatsetu_eval_report.json "$REPO/evaluation/bachatsetu_eval_report.json"

echo "[5/5] Verifying downloaded files..."
ls -lh "$REPO/data/" "$REPO/evaluation/"
