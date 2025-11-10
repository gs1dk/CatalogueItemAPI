# Endpoint-by-endpoint cURL examples

All samples assume:

```bash
export API_HOST=https://uat.gs1tradesync.dk:5443
export API_TOKEN="<jwt>"
export API_USER_EMAIL=you@example.com
export API_PASSWORD='secret'
```

Replace GTIN/GLN values with your own production data when leaving UAT.

---

## POST /Account/Token

```bash
curl -sS "$API_HOST/Account/Token" \
  -H 'Content-Type: application/json' \
  -d '{"UserEmail":"'"$API_USER_EMAIL"'","Password":"'"$API_PASSWORD"'"}'
```

Sample response:

```json
"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

## POST /CatalogueItem/Draft/CreateOne

```bash
curl -sS "$API_HOST/CatalogueItem/Draft/CreateOne" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "DraftItem": {
      "Identifier": "Draft_4e4b0865-cf17-4427-9a3a-378f46d31c04",
      "DataRecipient": "5712345000007",
      "TradeItem": {
        "Gtin": "01762525060043",
        "TargetSector": ["FMCG"],
        "TradeItemDescriptionModule": {
          "TradeItemDescriptionInformation": {
            "DescriptionShort": [{"LanguageCode":"da","Value":"Auto generated apple case"}],
            "BrandNameInformation": {"BrandName": "CodexBot"}
          }
        },
        "InformationProviderOfTradeItem": {
          "Gln": "5790000500017",
          "PartyName": "GS1 Denmark"
        },
        "TargetMarket": {"TargetMarketCountryCode":{"Value":"208"}}
      }
    }
  }'
```

Sample response:

```json
{
  "RequestIdentifier": "DraftRequest_1d7ba0c0-b541-453d-a6b7-85545f088812",
  "Gs1ResponseMessage": {
    "GS1Response": [
      {
        "TransactionException": [
          {
            "GS1Error": [
              {
                "ErrorLevel": "Error",
                "ErrorCode": "SYS24",
                "ErrorDescription": "Indholdsejer er ugyldig for afsender"
              }
            ]
          }
        ]
      }
    ]
  }
}
```

---

## POST /CatalogueItem/Draft/CreateMany

```bash
curl -sS "$API_HOST/CatalogueItem/Draft/CreateMany" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"Items":[{"Identifier":"Draft_a","DataRecipient":"5712345000007","TradeItem":{"Gtin":"01762525060099","TargetMarket":{"TargetMarketCountryCode":{"Value":"208"}}}},{"Identifier":"Draft_b","DataRecipient":"5712345000007","TradeItem":{"Gtin":"01762525060105","TargetMarket":{"TargetMarketCountryCode":{"Value":"208"}}}}]}'
```

Sample response:

```json
{ "RequestIdentifier": "DraftRequest_383bba40-17c1-4e36-8775-167b367197e9" }
```

---

## POST /CatalogueItem/Draft/GetOne

```bash
curl -sS "$API_HOST/CatalogueItem/Draft/GetOne" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"Gtin":"05740600992545","TargetMarket":"208","DataSource":"5712345000007"}'
```

Sample response excerpt (truncated):

```json
{
  "TradeItem": {
    "Gtin": "05740600992545",
    "InformationProviderOfTradeItem": {"Gln":"5790001333016","PartyName":"The Coca-Cola Company"},
    "TargetMarket": {"TargetMarketCountryCode":{"Value":"208"}}
  },
  "CatalogueItem": {
    "CatalogueItemState": "Draft",
    "LastUpdatedDate": "2025-11-07T11:52:03Z"
  }
}
```

---

## POST /CatalogueItem/Live/CreateMany

```bash
curl -sS "$API_HOST/CatalogueItem/Live/CreateMany" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{
    "DocumentCommand": "Add",
    "Items": [
      {
        "Identifier": "Hierarchy_9cfe",
        "DataRecipient": "5712345000007",
        "TradeItem": {"Gtin":"05740600992545","TargetMarket":{"TargetMarketCountryCode":{"Value":"208"}}},
        "CatalogueItemChildItemLink": [
          {
            "Quantity": 6,
            "CatalogueItem": {
              "Identifier": "Case_1",
              "TradeItem": {"Gtin":"05740600992538","TargetMarket":{"TargetMarketCountryCode":{"Value":"208"}}}
            }
          }
        ]
      }
    ]
  }'
```

Sample response:

```json
{ "RequestIdentifier": "HierarchyRequest_15d6a2b8-1736-4c4f-9cf5-54c1936de7e1" }
```

---

## POST /CatalogueItem/Live/WithdrawMany

```bash
curl -sS "$API_HOST/CatalogueItem/Live/WithdrawMany" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"Items":[{"Identifier":"WithdrawCase","DataRecipient":"5712345000007","Gtin":"05740600992545","TargetMarket":"208"}]}'
```

Sample response:

```json
{ "RequestIdentifier": "WithdrawRequest_0a9910c8-41a8-4820-b610-a32bb5274e6d" }
```

---

## POST /CatalogueItemPublication/AddMany

```bash
curl -sS "$API_HOST/CatalogueItemPublication/AddMany" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"Items":[{"Identifier":"pub_fb475453-b0c9-433d-bf9d-33921ca6c895","DataSource":"5712345000007","Gtin":"05740600992545","TargetMarket":"208","PublishToGln":["5712345000007"]}]}'
```

Sample response:

```json
{ "RequestIdentifier": "PublicationAddRequest_6e5ce7ed-9337-4fd9-829b-4bae3269c83b" }
```

---

## POST /CatalogueItemPublication/DeleteMany

```bash
curl -sS "$API_HOST/CatalogueItemPublication/DeleteMany" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"Items":[{"Identifier":"del_fb475453-b0c9","DataSource":"5712345000007","Gtin":"05740600992545","TargetMarket":"208"}]}'
```

Sample response:

```json
{ "RequestIdentifier": "PublicationDeleteRequest_7f4d7a2f-5d0b-4e0f-86bb-0a7e9136c83a" }
```

---

## POST /GdsnMessages/Inbound

```bash
curl -sS "$API_HOST/GdsnMessages/Inbound" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"MessageContent":"PHhtbD48R0RUTj5UZXN0PC9HRFROPjwveG1sPg=="}'
```

Sample response:

```
HTTP/1.1 500 Internal Server Error
{"Message":"An error has occurred."}
```

---

## POST /GrMessages/Inbound

```bash
curl -sS "$API_HOST/GrMessages/Inbound" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"MessageContent":"PHhtbD48R1I+VGVzdDwvR1I+PC94bWw+"}'
```

Sample response (current UAT behaviour):

```
HTTP/1.1 404 Not Found
```

---

## POST /Message/List

```bash
curl -sS "$API_HOST/Message/List" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"Filter":{"LastUpdatedDate":"2025-11-07T08:00:00Z"},"Paging":{"PageSize":5}}'
```

Sample response:

```json
{
  "Result": {
    "Items": [
      {
        "Id": 1153749,
        "Gtin": "05740600992545",
        "DataRecipient": "5790001333016",
        "Status": "Deleted",
        "LastChangeDate": "2025-11-07T13:04:55Z"
      }
    ],
    "NextPageOffset": ["1153749", "2025-11-07T13:04:55Z"]
  }
}
```

---

## POST /Message/GetReviewInformation

```bash
curl -sS "$API_HOST/Message/GetReviewInformation" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"MessageId":1153749}'
```

Sample response:

```json
{ "Items": [] }
```

---

## POST /RequestStatus/Get

```bash
curl -sS "$API_HOST/RequestStatus/Get" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"RequestIdentifier":"DraftRequest_1d7ba0c0-b541-453d-a6b7-85545f088812","IncludeGs1Response":true}'
```

Sample response:

```json
{
  "Status": "Done",
  "Gs1ResponseMessage": {
    "GS1Response": [
      {
        "TransactionException": [
          {
            "GS1Error": [
              {
                "ErrorLevel": "Error",
                "ErrorCode": "SYS24",
                "ErrorDescription": "Indholdsejer er ugyldig for afsender"
              }
            ]
          }
        ]
      }
    ]
  }
}
```
