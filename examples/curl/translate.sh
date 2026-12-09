#!/usr/bin/env bash
# Translate a video (public https URL, 3 to 600 seconds, with audio) and download the result.
# Usage: ./translate.sh https://example.com/video.mp4 en [traduci|labiale|bocca]
#   traduci: voice and subtitles, 0.016 EUR/s | labiale: timed voice, 0.018 EUR/s | bocca: real lip sync, 0.022 EUR/s
set -euo pipefail
: "${PLANCIA_API_KEY:?set PLANCIA_API_KEY}"
URL=${1:?video url}; LANG_TO=${2:?it|en|es|fr|de|pt}; MODE=${3:-traduci}
API=https://plancia.io
AUTH="Authorization: Bearer $PLANCIA_API_KEY"
KEY="translate-$(date +%s)-$RANDOM"   # idempotency key: a retry with the same key is never charged twice

JOB=$(jq -n --arg u "$URL" --arg l "$LANG_TO" --arg m "$MODE" '{video_url:$u, lingua:$l, modo:$m}' |
  curl -s -X POST "$API/v1/traduzioni" -H "$AUTH" -H "Content-Type: application/json" -H "Idempotency-Key: $KEY" -d @-)
echo "$JOB" | jq '{job_id, prezzo_eur, secondi_video, attesa_stimata_secondi}'
ID=$(echo "$JOB" | jq -r .job_id)
[ "$ID" != "null" ] || { echo "$JOB" | jq .error; exit 1; }

while true; do
  sleep 10
  STATE=$(curl -s "$API/v1/jobs/$ID" -H "$AUTH")
  case $(echo "$STATE" | jq -r .stato) in
    completato) curl -sL -o "translated-$ID.mp4" "$API/v1/jobs/$ID/file.mp4" -H "$AUTH"; echo "saved translated-$ID.mp4"; break ;;
    fallito)    echo "$STATE" | jq '{stato, errore}'; echo "the charge was refunded"; exit 1 ;;
  esac
done
