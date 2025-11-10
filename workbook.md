# Discovery Workbook – Catalogue Item API (GS1 Denmark UAT)

## Methodology
1. **Initial exploration**
   - Loaded `https://uat.gs1tradesync.dk:5443/helpPages/catalogueItemApi/index#!` via Chrome DevTools MCP.
   - Captured the Swagger JSON (`/docs/v01/catalogueItemApi`) and confirmed the host/base path.
   - Retrieved a bearer token using the credentials stored in `API_MAPPER/[uatMyProductApi]/env.env` (DevTools reqid 28).
   - Logged all assets requested during page load (reqids 1‑27) for provenance.

2. **Interactive discovery**
   - Injected the bearer token into the Swagger UI (`input_apiKey`).
   - For every operation under `CatalogueItem`, `CatalogueItemPublication`, `Messages`, and `RequestStatus`, clicked *Try it out* with real payloads derived from the sample catalogue items stored in `API_MAPPER/[uatMyProductApi]/examples/data`.
   - Captured each request/response pair using `list_network_requests` / `get_network_request` (reqids noted below).
   - Negative scenarios were intentionally triggered (e.g., missing InformationProvider, duplicate publication) to map GS1 error codes.

3. **API analysis**
   - Grouped endpoints into Draft, Live, Publication, Messaging, and XML ingest categories.
   - Identified composite keys (GTIN + TargetMarket [+ DataSource/DataRecipient]) and asynchronous patterns (RequestIdentifier + `/RequestStatus/Get`).
   - Documented throttling (approx. 1 request/second) and error payload structures.

## Captured Requests
| reqid | Endpoint | Payload highlight | Response highlight |
| --- | --- | --- | --- |
| 28 | `POST /Account/Token` | `{UserEmail, Password}` | JWT string in body. |
| 31 | `POST /CatalogueItem/Draft/CreateOne` | Synthetic `DraftItem` (GTIN `01762525060043`) | `RequestIdentifier` + GS1 error `SYS24`. |
| 35 | `POST /RequestStatus/Get` | `{RequestIdentifier: DraftRequest_1d7...}` | `Status: Done` + same GS1 error. |
| 38 | `POST /CatalogueItem/Draft/GetOne` | `{Gtin:05740600992545, TargetMarket:208}` | Full Coca-Cola draft payload (TradeItem + CatalogueItemInfo). |
| 41 | `POST /CatalogueItem/Draft/CreateMany` | Two auto-generated cases | `RequestIdentifier: DraftRequest_383b...`. |
| 42 | `POST /RequestStatus/Get` | Polling previous request | `Status: Failed`. |
| 46 | `POST /CatalogueItem/Live/CreateMany` | Pallet + child case with InformationProvider | `HierarchyRequest_*` + GS1 schema errors (`G361`, `SCHEMA`). |
| 49 | `POST /CatalogueItem/Live/WithdrawMany` | `{Gtin:05740600992545, TargetMarket:208}` | `WithdrawRequest_*`. |
| 50 | `POST /RequestStatus/Get` | Poll withdraw request | `Status: Done`, GS1 errors `SYS01` (publication missing). |
| 54 | `POST /CatalogueItemPublication/AddMany` | Publish Coca-Cola case to GLN | `PublicationAddRequest_*`; subsequent status returns `910.032` / `910.036`. |
| 58 | `POST /CatalogueItemPublication/DeleteMany` | Remove target-market publication | `PublicationDeleteRequest_*`. |
| 59 | `POST /RequestStatus/Get` | Poll delete request | `TransactionResponse -> ACCEPTED`. |
| 64 | `POST /Message/List` | `LastUpdatedDate` filter (7 days) | List of message IDs (1153749–1153753) with status `Deleted/Accepted`. |
| 67 | `POST /Message/GetReviewInformation` | `MessageId:1153749` | `{ Items: [] }` (no extra review info). |
| 60 | `POST /GdsnMessages/Inbound` | Base64 `<test>` XML | HTTP 500 (invalid payload). |
| 61 | `POST /GrMessages/Inbound` | Base64 `<grMessage>` | HTTP 404 (endpoint disabled). |

## Endpoint Groups & Patterns
### Draft Catalogue Items
- **Composite key:** `DraftItem.TradeItem.Gtin` + `TradeItem.TargetMarket.TargetMarketCountryCode` (+ optional `DataRecipient`/`DataSource`).
- **Sync vs async:** `/Draft/CreateOne` is synchronous; `/Draft/CreateMany` is asynchronous and must be polled.
- **Validation feedback:** GS1 error codes (e.g., `SYS24`) are embedded inside `Gs1ResponseMessage` even when HTTP 200.

### Live Hierarchies
- **Payload:** `DocumentCommand (Add|Change|Correct)` + hierarchy of parent/child TradeItems.
- **Errors:** Schema violations return HTTP 400 with `ModelState` details; GS1-level errors (e.g., `G361`) appear when polling RequestStatus.
- **Withdraw:** Accepts simple references but requires that the publication exists (`SYS01` otherwise).

### Publications
- **Constraints:** Cannot set `PublishToGln` and `PublishToTargetMarket` simultaneously. Target-market publications must be removed before GLN publications can be added.
- **CIP capability:** Error `910.032` indicates the target partner lacks “Can Handle CIP” in configuration.
- **Status tracking:** Both add and delete operations rely on `RequestStatus/Get` for final GS1 confirmation.

### Messaging
- **List & review:** `/Message/List` supports keyset paging via `Paging.PageSize` + `Paging.Offset[]`. `/Message/GetReviewInformation` takes a numeric message ID from the list.
- **Use case:** Monitor asynchronous publication/withdrawal results without polling every identifier individually.

### XML ingest
- **`/GdsnMessages/Inbound`:** Content must be a Base64-encoded GS1 XML document. Minimal `<test>` payload produced HTTP 500, indicating strict validation.
- **`/GrMessages/Inbound`:** UAT currently returns 404, suggesting the endpoint is either disabled or behind additional routing.

## Authentication & Headers
- All endpoints except `/Account/Token` require `Authorization: Bearer <JWT>`.
- JSON endpoints accept/produce `application/json`; XML ingest allows `application/xml` or `text/xml` as documented.
- Setting `IncludeGs1Response=true` on RequestStatus calls is essential to retrieve detailed failure causes.

## Composite Keys & Pagination
- Draft/live references rely on GTIN + TargetMarket + DataSource/DataRecipient.
- `/Message/List` pagination uses `Paging.Offset` (array) returned as `NextPageOffset` in the response.
- `/CatalogueItem/Draft/CreateMany` returns a `RequestIdentifier` per batch; no page-based pagination.

## Error Catalogue
| Code | Source | Meaning |
| --- | --- | --- |
| SYS24 | GS1 response (Draft create) | Invalid content owner for sender. |
| SYS01 | GS1 response (Withdraw) | Related publication does not exist. |
| G361 | GS1 response (Live create) | General XSD failure. |
| SCHEMA | GS1 response (Live create) | Invalid child element order (`targetMarket` out of place). |
| 910.032 | Publication add | Partner not configured with "Can Handle CIP". |
| 910.036 | Publication add | Already published to target market; must delete TM publication first. |
| HTTP 500 | `/GdsnMessages/Inbound` | Invalid/empty XML payload. |
| HTTP 404 | `/GrMessages/Inbound` | Endpoint unavailable. |

## Architecture Insights
- The Swagger UI still serves a Swagger 2.0 spec; OpenAPI 3 file (`openapi.yaml`) normalizes the structure for tooling.
- All catalogue endpoints share a single throttled API gateway; spacing calls by ≥1 second avoids `429` responses.
- GS1 error payloads are embedded JSON objects with nested lists (`GS1Response`, `TransactionException`, `GS1Error`). Treat them as opaque blobs unless you need to parse specific fields.
- Request identifiers follow `<Operation>Request_<GUID>` naming, which makes it easy to correlate logs.
- XML ingest endpoints expect Base64 payloads even though the spec lists `application/xml`—the body wrapper remains JSON.

## References
- Sample TradeItems used in testing: see `API_MAPPER/[uatMyProductApi]/examples/data/*.json`.
- Full draft payload (wrapped for /CatalogueItem/Draft/CreateOne): `API_MAPPER/[uatCatalogueItemApi]/examples/data/full-draft.json`.
- Scripts for reproducing the captured calls: `API_MAPPER/[uatCatalogueItemApi]/examples/` (Bash, Node, Python).
- Endpoint-by-endpoint cURL payloads: `API_MAPPER/[uatCatalogueItemApi]/examples/all-endpoints.md`.
