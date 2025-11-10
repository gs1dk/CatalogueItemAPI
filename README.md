# Catalogue Item API (GS1 Denmark UAT)

## Overview
- **Base URL:** `https://uat.gs1tradesync.dk:5443`
- **Purpose:** Create, publish, withdraw, and inspect catalogue items (draft + live) for GS1 Denmark data pool participants.
- **Spec status:** Reverse engineered from the Swagger UI on 2025-11-07; see `openapi.yaml` for an OpenAPI 3.0 description.
- **Throttling:** Observed limit of ~1 API call/second from the UI. Scripted calls should respect this to avoid `429` errors.

## Authentication
1. Call `POST /Account/Token` with your GS1 email + password. The response body is the JWT string.
2. Send the JWT in `Authorization: Bearer <token>` for every other endpoint.
3. Tokens expire after 48 hours. Refresh as needed; never commit credentials into documentation.

```bash
API_HOST=https://uat.gs1tradesync.dk:5443 \
USER_EMAIL="you@example.com" \
PASSWORD="P@ssw0rd!" \
examples/get-token.sh > token.txt
```

## Quick Start
1. **Create a draft:** `POST /CatalogueItem/Draft/CreateOne` with a `DraftItem` built from the sample payloads in `API_MAPPER/[uatMyProductApi]/examples/data`.
2. **Poll status:** Use the `RequestIdentifier` with `POST /RequestStatus/Get` (set `IncludeGs1Response=true` to pull GS1 error details).
3. **Publish or withdraw:** Use `CatalogueItemPublication/AddMany` or `/DeleteMany` to control target-market publications. Keep in mind that GLN and target-market publications are mutually exclusive.
4. **Inspect messages:** `/Message/List` returns message metadata with paging offsets; `/Message/GetReviewInformation` drills into a single ID.

## Endpoint Summary
| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| POST | /Account/Token | none | Exchange credentials for JWT. |
| POST | /CatalogueItem/Draft/CreateOne | bearer | Synchronous draft save; returns GS1 response inline. |
| POST | /CatalogueItem/Draft/CreateMany | bearer | Async draft batch; poll `/RequestStatus/Get`. |
| POST | /CatalogueItem/Draft/GetOne | bearer | Retrieve draft by GTIN/market. |
| POST | /CatalogueItem/Live/CreateMany | bearer | Async hierarchy creation. GS1 schema errors surfaced via RequestStatus. |
| POST | /CatalogueItem/Live/WithdrawMany | bearer | Async withdrawal (requires existing publications). |
| POST | /CatalogueItemPublication/AddMany | bearer | Publish to GLN _or_ target market; both together are invalid. |
| POST | /CatalogueItemPublication/DeleteMany | bearer | Remove target-market publications. |
| POST | /GdsnMessages/Inbound | bearer | Base64-encoded XML; invalid XML yields HTTP 500. |
| POST | /GrMessages/Inbound | bearer | Endpoint currently returns 404 in UAT. |
| POST | /Message/List | bearer | Filter + paginate messages (status, recipient, timestamp). |
| POST | /Message/GetReviewInformation | bearer | Pull detailed review data for one message ID. |
| POST | /RequestStatus/Get | bearer | Poll any `*Request_*` identifier for status and GS1 feedback. |

## Common Use Cases
- **Draft lifecycle:** Create draft → fix GS1 validation issues → retrieve the payload for editing.
- **Mass publishing:** Chain `CreateMany` + `CatalogueItemPublication/AddMany`, capturing the returned identifiers for auditing.
- **Error diagnostics:** Always set `IncludeGs1Response=true` when polling request status to capture GS1 error codes (e.g., `SYS24`, `910.032`).
- **Message auditing:** Use `/Message/List` with `LastUpdatedDate` + paging to monitor what was published/withdrawn overnight.

## Examples
Reusable scripts are under `examples/`:
- `get-token.sh`: obtains a JWT via `/Account/Token`.
- `catalogue.sh`: Bash workflow covering draft creation, status polling, publication add/delete.
- `catalogue.js`: Node script that queues draft batches and prints RequestStatus results.
- `catalogue.py`: Python helper for draft/Live/Publication flows using the captured sample GTIN (`05740600992545`).
- `all-endpoints.md`: cURL payloads + sample responses for every documented endpoint.
- `example.sh` / `example.js` / `example.py`: submit the fully populated SDP sample so users can inspect every TradeItem module that the API accepts.

### Full Draft Sample
- `examples/data/full-draft.json` is the raw JSON returned by `/SdpCatalogueItem/Many`, so it keeps the exact spacing/structure from the source system (hundreds of attributes across description, measurements, handling, logistics, tax, etc.).
- The example scripts automatically wrap that raw `TradeItem` into the required `{ DraftItem: { ... } }` payload. Override `DATA_FILE`, `GTIN`, or `DATA_RECIPIENT` if you want to swap product identities while keeping the rest of the structure intact.
- Run `./examples/example.sh` (or the JS/Python variants) to push the sample through `/CatalogueItem/Draft/CreateOne` and immediately poll `RequestStatus/Get` for GS1 validation feedback.

Each script accepts the following environment variables:
- `API_HOST` (defaults to the UAT host)
- `API_TOKEN` or (`API_USER_EMAIL` + `API_PASSWORD`)
- `DATA_RECIPIENT`, `DATA_SOURCE`, `GTIN` for overriding the sample payloads.

## File Map
- `openapi.yaml` – OpenAPI 3 spec.
- `README.md` – this guide.
- `workbook.md` – detailed methodology, traffic logs, and GS1 error catalog.
- `INDEX.md` – quick navigation.
- `examples/` – runnable Bash, JS, and Python workflows.
