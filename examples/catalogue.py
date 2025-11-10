#!/usr/bin/env python3
"""
catalogue.py - Python workflow for the GS1 Denmark Catalogue Item API (UAT).

Usage:
  API_USER_EMAIL=you@example.com API_PASSWORD=secret \
  python examples/catalogue.py

or set API_TOKEN directly to reuse an existing bearer token. Optional env vars:
  API_HOST (default: https://uat.gs1tradesync.dk:5443)
  DATA_RECIPIENT, DATA_SOURCE, GTIN, TARGET_MARKET
"""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
import urllib.error
import urllib.request
from datetime import datetime, timedelta


API_HOST = os.getenv("API_HOST", "https://uat.gs1tradesync.dk:5443")
DATA_RECIPIENT = os.getenv("DATA_RECIPIENT", "5712345000007")
DATA_SOURCE = os.getenv("DATA_SOURCE", "5712345000007")
GTIN = os.getenv("GTIN", "05740600992545")
TARGET_MARKET = os.getenv("TARGET_MARKET", "208")


def log(title: str, payload) -> None:
    """Pretty-print helper."""
    print(f"\n[{title}]")
    if payload is None:
        print("(empty)")
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False))


def fetch_token() -> str:
    token = os.getenv("API_TOKEN")
    if token:
        return token
    email = os.getenv("API_USER_EMAIL")
    password = os.getenv("API_PASSWORD")
    gln = os.getenv("API_GLN")
    if not email or not password:
        sys.exit("Set API_TOKEN or API_USER_EMAIL/API_PASSWORD")

    payload = {"UserEmail": email, "Password": password}
    if gln:
        payload["Gln"] = gln
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{API_HOST}/Account/Token",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode("utf-8").strip()
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        raise SystemExit(f"/Account/Token failed ({err.code}): {detail or err.reason}")
    return body.strip('"')


def post_json(path: str, token: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{API_HOST}{path}",
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"{path} failed ({err.code}): {detail or err.reason}") from err


def build_draft_payload() -> dict:
    return {
        "DraftItem": {
            "Identifier": f"Draft_{uuid.uuid4()}",
            "DataRecipient": DATA_RECIPIENT,
            "TradeItem": {
                "Gtin": GTIN,
                "TargetSector": ["FMCG"],
                "TradeItemDescriptionModule": {
                    "TradeItemDescriptionInformation": {
                        "DescriptionShort": [
                            {"LanguageCode": "da", "Value": "Codex demo apple case"}
                        ],
                        "BrandNameInformation": {"BrandName": "CodexBot"},
                    }
                },
                "InformationProviderOfTradeItem": {
                    "Gln": "5790000500017",
                    "PartyName": "GS1 Denmark",
                },
                "TargetMarket": {"TargetMarketCountryCode": {"Value": TARGET_MARKET}},
            },
        }
    }


def build_publication_payload() -> dict:
    return {
        "Items": [
            {
                "Identifier": f"pub_{uuid.uuid4()}",
                "DataSource": DATA_SOURCE,
                "Gtin": GTIN,
                "TargetMarket": TARGET_MARKET,
                "PublishToGln": [DATA_RECIPIENT],
            }
        ]
    }


def poll_status(token: str, request_id: str) -> dict:
    payload = {
        "RequestIdentifier": request_id,
        "IncludeGs1Response": True,
    }
    return post_json("/RequestStatus/Get", token, payload)


def list_messages(token: str) -> dict:
    since = (datetime.utcnow() - timedelta(days=1)).isoformat(timespec="seconds") + "Z"
    payload = {"Filter": {"LastUpdatedDate": since}, "Paging": {"PageSize": 5}}
    return post_json("/Message/List", token, payload)


def main() -> None:
    token = fetch_token()
    log("Token acquired", {"prefix": token[:16] + "...", "host": API_HOST})

    draft_payload = build_draft_payload()
    draft_resp = post_json("/CatalogueItem/Draft/CreateOne", token, draft_payload)
    log("Draft CreateOne", draft_resp)
    time.sleep(1)  # respect observed throttling

    draft_request_id = draft_resp.get("RequestIdentifier")
    if draft_request_id:
        status = poll_status(token, draft_request_id)
        log(f"RequestStatus {draft_request_id}", status)
        time.sleep(1)

    pub_payload = build_publication_payload()
    pub_resp = post_json("/CatalogueItemPublication/AddMany", token, pub_payload)
    log("Publication AddMany", pub_resp)
    time.sleep(1)

    pub_id = pub_resp.get("RequestIdentifier")
    if pub_id:
        pub_status = poll_status(token, pub_id)
        log(f"RequestStatus {pub_id}", pub_status)
        time.sleep(1)

    messages = list_messages(token)
    log("Message List (last 24h)", messages)

    items = messages.get("Result", {}).get("Items") or []
    if items:
        first_id = items[0]["Id"]
        review = post_json("/Message/GetReviewInformation", token, {"MessageId": first_id})
        log(f"Message review {first_id}", review)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as err:
        sys.exit(str(err))
