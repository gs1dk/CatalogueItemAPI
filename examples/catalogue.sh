#!/usr/bin/env bash
# catalogue.sh - Bash workflow for Draft -> RequestStatus -> Publication flows
# Requires API_TOKEN (or API_USER_EMAIL/API_PASSWORD to auto-login).

set -euo pipefail

API_HOST=${API_HOST:-https://uat.gs1tradesync.dk:5443}
API_TOKEN=${API_TOKEN:-}
API_USER_EMAIL=${API_USER_EMAIL:-}
API_PASSWORD=${API_PASSWORD:-}
DATA_RECIPIENT=${DATA_RECIPIENT:-5712345000007}
DATA_SOURCE=${DATA_SOURCE:-5712345000007}
GTIN=${GTIN:-05740600992545}
TARGET_MARKET=${TARGET_MARKET:-208}

log() { printf '\n[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }

ensure_token() {
  if [[ -n $API_TOKEN ]]; then
    return
  fi
  if [[ -z $API_USER_EMAIL || -z $API_PASSWORD ]]; then
    echo "Set API_TOKEN or API_USER_EMAIL/API_PASSWORD" >&2
    exit 1
  fi
  payload=$(printf '{"UserEmail":"%s","Password":"%s"}' "$API_USER_EMAIL" "$API_PASSWORD")
  API_TOKEN=$(curl -sS "$API_HOST/Account/Token" -H 'Content-Type: application/json' -d "$payload")
  API_TOKEN=${API_TOKEN%"}
  API_TOKEN=${API_TOKEN#"}
}

post_json() {
  local path=$1 body=$2
  curl -sS "$API_HOST$path" \
    -H "Authorization: Bearer $API_TOKEN" \
    -H 'Content-Type: application/json' \
    -d "$body"
}

poll_status() {
  local id=$1
  post_json '/RequestStatus/Get' "{\"RequestIdentifier\":\"$id\",\"IncludeGs1Response\":true}" | jq .
}

ensure_token

log "Create single draft"
draft_payload=$(jq -n --arg dr "$DATA_RECIPIENT" --arg gtin "$GTIN" --arg tm "$TARGET_MARKET" --arg id "Draft_$(uuidgen)" '
  {
    DraftItem: {
      Identifier: $id,
      DataRecipient: $dr,
      TradeItem: {
        Gtin: $gtin,
        TargetSector: ["FMCG"],
        TradeItemDescriptionModule: {
          TradeItemDescriptionInformation: {
            DescriptionShort: [{LanguageCode: "da", Value: "Codex demo"}],
            BrandNameInformation: {BrandName: "CodexBot"}
          }
        },
        InformationProviderOfTradeItem: {
          Gln: "5790000500017",
          PartyName: "GS1 Denmark"
        },
        TargetMarket: {
          TargetMarketCountryCode: {Value: $tm}
        }
      }
    }
  }
')
draft_resp=$(post_json '/CatalogueItem/Draft/CreateOne' "$draft_payload")
request_id=$(jq -r '.RequestIdentifier' <<<"$draft_resp")
log "Draft response" && jq . <<<"$draft_resp"

if [[ -n $request_id && $request_id != null ]]; then
  log "Poll RequestStatus for $request_id"
  poll_status "$request_id"
fi

log "Publish to GLN"
pub_payload=$(jq -n --arg gtin "$GTIN" --arg tm "$TARGET_MARKET" --arg ds "$DATA_SOURCE" --arg id "pub_$(uuidgen)" --arg gln "$DATA_RECIPIENT" '
  { Items: [{ Identifier: $id, DataSource: $ds, Gtin: $gtin, TargetMarket: $tm, PublishToGln: [$gln] }] }
')
pub_resp=$(post_json '/CatalogueItemPublication/AddMany' "$pub_payload")
pub_id=$(jq -r '.RequestIdentifier' <<<"$pub_resp")
log "Publication response" && jq . <<<"$pub_resp"
if [[ -n $pub_id && $pub_id != null ]]; then
  log "Poll RequestStatus for $pub_id"
  poll_status "$pub_id"
fi

log "List recent messages"
msg_payload=$(jq -n '{Filter:{LastUpdatedDate: (now - 86400 | todate)}, Paging:{PageSize:5}}')
post_json '/Message/List' "$msg_payload" | jq .
