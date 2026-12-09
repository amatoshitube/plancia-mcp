#!/usr/bin/env bash
# Create a 10-second AI clip from a description, wait for it and download it.
# Usage: ./clip.sh "Slow waves at sunset, golden light" [9:16|16:9] [standard|alta|premium]
set -euo pipefail
: "${PLANCIA_API_KEY:?set PLANCIA_API_KEY}"
PROMPT=${1:?description of the scene}; FORMAT=${2:-9:16}; QUALITY=${3:-standard}
API=https://plancia.io
AUTH="Authorization: Bearer $PLANCIA_API_KEY"

JOB=$(jq -n --arg p "$PROMPT" --arg f "$FORMAT" --arg q "$QUALITY" '{prompt:$p, durata:10, formato:$f, qualita:$q}' |
  curl -s -X POST "$API/v1/clip" -H "$AUTH" -H "Content-Type: application/json" -d @-)
echo "$JOB" | jq '{job_id, prezzo_eur, saldo_eur, attesa_stimata_secondi}'
ID=$(echo "$JOB" | jq -r .job_id)
[ "$ID" != "null" ] || { echo "$JOB" | jq .error; exit 1; }

while true; do                      # max 30 requests per minute per key: poll every 6 seconds
  sleep 6
  STATE=$(curl -s "$API/v1/jobs/$ID" -H "$AUTH")
  case $(echo "$STATE" | jq -r .stato) in
    completato) curl -sL -o "clip-$ID.mp4" "$API/v1/jobs/$ID/file.mp4" -H "$AUTH"; echo "saved clip-$ID.mp4"; break ;;
    fallito)    echo "$STATE" | jq '{stato, errore}'; echo "the charge was refunded"; exit 1 ;;
  esac
done
