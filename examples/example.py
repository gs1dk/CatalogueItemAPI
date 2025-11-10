#!/usr/bin/env python3
"""
example.py - Submit the full SDP sample as a CatalogueItem draft.
The data file contains hundreds of TradeItem attributes so you can map every field.
"""

from __future__ import annotations

import json
import os
import sys
import uuid
import urllib.request
import urllib.error
from pathlib import Path


API_HOST = os.getenv("API_HOST", "https://uat.gs1tradesync.dk:5443")
API_TOKEN = os.getenv("API_TOKEN")
API_USER_EMAIL = os.getenv("API_USER_EMAIL")
API_PASSWORD = os.getenv("API_PASSWORD")
DATA_RECIPIENT = os.getenv("DATA_RECIPIENT", "5712345000007")
GTIN_OVERRIDE = os.getenv("GTIN")
DATA_FILE = Path(
    os.getenv("DATA_FILE")
    or Path(__file__).resolve().parent / "data" / "full-draft.json"
)


def get_token() -> str:
    if API_TOKEN:
        return API_TOKEN
    if not API_USER_EMAIL or not API_PASSWORD:
        raise SystemExit("Set API_TOKEN or API_USER_EMAIL/API_PASSWORD")
    payload = json.dumps(
        {"UserEmail": API_USER_EMAIL, "Password": API_PASSWORD}
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{API_HOST}/Account/Token",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = resp.read().decode("utf-8").strip()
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
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"{path} failed ({err.code}): {detail or err.reason}") from err


def load_payload() -> dict:
    if not DATA_FILE.exists():
        raise SystemExit(f"Data file not found: {DATA_FILE}")
    raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    trade_item = raw.get("TradeItem") or raw.get("DraftItem", {}).get("TradeItem")
    if not trade_item:
        raise SystemExit("Data file does not contain TradeItem")
    trade_item_copy = json.loads(json.dumps(trade_item))
    if GTIN_OVERRIDE:
        trade_item_copy["Gtin"] = GTIN_OVERRIDE
    return {
        "DraftItem": {
            "Identifier": f"Draft_{uuid.uuid4()}",
            "DataRecipient": DATA_RECIPIENT,
            "TradeItem": trade_item_copy,
        }
    }


def main() -> None:
    token = get_token()
    payload = load_payload()
    modules = len(payload["DraftItem"]["TradeItem"].keys())
    print(f"Submitting Draft/CreateOne with {modules} TradeItem modules from {DATA_FILE.name}")
    resp = post_json("/CatalogueItem/Draft/CreateOne", token, payload)
    print(json.dumps(resp, indent=2))

    request_id = resp.get("RequestIdentifier")
    if request_id:
        status = post_json(
            "/RequestStatus/Get",
            token,
            {"RequestIdentifier": request_id, "IncludeGs1Response": True},
        )
        print("RequestStatus:")
        print(json.dumps(status, indent=2))


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as err:
        sys.exit(str(err))
