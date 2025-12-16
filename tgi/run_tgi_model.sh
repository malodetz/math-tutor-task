#!/bin/bash
set -e

# ====== load .env ======
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
set -a
source "${SCRIPT_DIR}/.env"
set +a

echo "Env path: ${SCRIPT_DIR}/.env"

# ====== stop existing compose stack if exists ======
if docker compose ps -q tgi >/dev/null 2>&1 && [ -n "$(docker compose ps -q tgi)" ]; then
  echo "Existing TGI container found, stopping compose stack..."
  docker compose down
fi


# ====== config ======
HOST=${TGI_HOST:-127.0.0.1}
PORT=${PORT:-9998}

MODEL_ID=${MODEL_ID:-Qwen/Qwen2.5-Math-1.5B-Instruct}
CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}

echo "Starting TGI via docker compose..."
echo "Model: ${MODEL_ID}"
echo "GPU:   ${CUDA_VISIBLE_DEVICES}"
echo "Addr:  ${HOST}:${PORT}"


# ====== GPU CHECK ======
if [ -z "${CUDA_VISIBLE_DEVICES}" ]; then
  echo "ERROR: CUDA_VISIBLE_DEVICES is not set"
  exit 1
fi

GPU_ID="${CUDA_VISIBLE_DEVICES}"

echo "Checking GPU ${GPU_ID}..."

PIDS=$(nvidia-smi -i "${GPU_ID}" \
  --query-compute-apps=pid \
  --format=csv,noheader | tr -d ' ')

if [ -n "${PIDS}" ]; then
  echo "ERROR: GPU ${GPU_ID} already in use"
  nvidia-smi -i "${GPU_ID}"
  exit 1
fi

USED_MEM=$(nvidia-smi -i "${GPU_ID}" \
  --query-gpu=memory.used \
  --format=csv,noheader,nounits | tr -d ' ')

if [ "${USED_MEM}" -gt 500 ]; then
  echo "ERROR: GPU ${GPU_ID} memory used: ${USED_MEM} MB"
  exit 1
fi

echo "GPU ${GPU_ID} is free."


# ====== START COMPOSE ======
docker compose up -d


# ====== WAIT FOR API ======
MAX_TRIES=12
SLEEP_SEC=10
for i in $(seq 1 "$MAX_TRIES"); do
  if curl -fsS \
    -H "Authorization: Bearer ${API_KEY}" \
    "http://${HOST}:${PORT}/health" >/dev/null; then
    echo "TGI API is up."
    break
  fi

  if [ "$i" -eq "$MAX_TRIES" ]; then
    echo "ERROR: TGI did not start"
    exit 1
  fi

  sleep "$SLEEP_SEC"
done

echo "Running test request..."

curl -Ssv "http://${HOST}:${PORT}/generate" \
  -H "Authorization: Bearer ${API_KEY}" \
  -H "Content-Type: application/json" \
  -d @- <<EOF
{
  "inputs": "Deep learning is a",
  "parameters": {
    "max_new_tokens": 20
  }
}
EOF

echo
echo "TGI API: http://${HOST}:${PORT}"
