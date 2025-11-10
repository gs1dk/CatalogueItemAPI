#!/usr/bin/env bash
# example.sh - submit a fully-populated draft item using the captured SDP payload.
# The payload shows every major TradeItem module so end users can see where data lives.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_HOST=${API_HOST:-https://uat.gs1tradesync.dk:5443}
API_TOKEN=${API_TOKEN:-}
API_USER_EMAIL=${API_USER_EMAIL:-}
API_PASSWORD=${API_PASSWORD:-}
DATA_FILE=${DATA_FILE:-"$SCRIPT_DIR/data/full-draft.json"}
DATA_RECIPIENT=${DATA_RECIPIENT:-5712345000007}
GTIN=${GTIN:-}

if [[ ! -f "$DATA_FILE" ]]; then
  echo "Data file not found: $DATA_FILE" >&2
  exit 1
fi

ensure_token() {
  if [[ -n $API_TOKEN ]]; then
    return
  fi
  if [[ -z $API_USER_EMAIL || -z $API_PASSWORD ]]; then
    echo "Set API_TOKEN or API_USER_EMAIL/API_PASSWORD" >&2
    exit 1
  fi
  payload=$(printf '{"UserEmail":"%s","Password":"%s"}' "$API_USER_EMAIL" "$API_PASSWORD")
  token=$(curl -sS "$API_HOST/Account/Token" -H 'Content-Type: application/json' -d "$payload")
  API_TOKEN=${token%\"}
  API_TOKEN=${API_TOKEN#\"}
}

ensure_token

log() { printf '\n[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }

log "Loading raw TradeItem from $DATA_FILE"
payload=$(jq \
  --arg id "Draft_$(uuidgen)" \
  --arg dr "$DATA_RECIPIENT" \
  --arg gtin "$GTIN" \
  '
    {
      DraftItem: {
        Identifier: $id,
        DataRecipient: $dr,
        TradeItem: (
          if ($gtin | length) > 0 then
            .TradeItem * { Gtin: $gtin }
          else
            .TradeItem
          end
        )
      }
    }
  ' "$DATA_FILE")

log "Submitting /CatalogueItem/Draft/CreateOne (TradeItem keys: $(jq -r '.DraftItem.TradeItem | keys | length' <<<"$payload") modules)"
response=$(curl -sS "$API_HOST/CatalogueItem/Draft/CreateOne" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d "$payload")

echo "$response" | jq '.'

if request_id=$(jq -r '.RequestIdentifier // empty' <<<"$response"); then
  log "Polling /RequestStatus/Get for $request_id"
  curl -sS "$API_HOST/RequestStatus/Get" \
    -H "Authorization: Bearer $API_TOKEN" \
    -H 'Content-Type: application/json' \
    -d "{\"RequestIdentifier\":\"$request_id\",\"IncludeGs1Response\":true}" | jq '.'
fi
