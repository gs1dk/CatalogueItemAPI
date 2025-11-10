#!/usr/bin/env node
/**
 * catalogue.js - Node.js workflow for the Catalogue Item API (UAT).
 * Requires Node 18+ (built-in fetch). Set API_TOKEN with a valid bearer string.
 */

const API_HOST = process.env.API_HOST ?? 'https://uat.gs1tradesync.dk:5443';
const API_TOKEN = process.env.API_TOKEN;
if (!API_TOKEN) {
  console.error('Set API_TOKEN before running (see examples/get-token.sh).');
  process.exit(1);
}

const headers = {
  'Authorization': `Bearer ${API_TOKEN}`,
  'Content-Type': 'application/json',
};

async function post(path, body) {
  const response = await fetch(`${API_HOST}${path}`, {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  });
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`${path} failed (${response.status}): ${text}`);
  }
  return text ? JSON.parse(text) : {};
}

async function main() {
  // Create a draft batch (async) using two GTINs.
  const batchPayload = {
    Items: [0, 1].map((offset) => ({
      Identifier: `Draft_${crypto.randomUUID()}`,
      DataRecipient: '5712345000007',
      TradeItem: {
        Gtin: String(Date.now() + offset).slice(-14).padStart(14, '0'),
        TargetSector: ['FMCG'],
        TradeItemDescriptionModule: {
          TradeItemDescriptionInformation: {
            DescriptionShort: [{ LanguageCode: 'da', Value: 'Codex demo case' }],
            BrandNameInformation: { BrandName: 'CodexBot' },
          },
        },
        InformationProviderOfTradeItem: { Gln: '5790000500017', PartyName: 'GS1 Denmark' },
        TargetMarket: { TargetMarketCountryCode: { Value: '208' } },
      },
    })),
  };
  const createMany = await post('/CatalogueItem/Draft/CreateMany', batchPayload);
  console.log('Draft CreateMany:', createMany);

  if (createMany.RequestIdentifier) {
    const status = await post('/RequestStatus/Get', {
      RequestIdentifier: createMany.RequestIdentifier,
      IncludeGs1Response: true,
    });
    console.log('Draft status:', status);
  }

  // Query catalogue messages modified in the last 24h.
  const since = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
  const list = await post('/Message/List', {
    Filter: { LastUpdatedDate: since },
    Paging: { PageSize: 5 },
  });
  console.log('Message list:', JSON.stringify(list, null, 2));

  if (list?.Result?.Items?.length) {
    const messageId = list.Result.Items[0].Id;
    const details = await post('/Message/GetReviewInformation', { MessageId: messageId });
    console.log(`Review info for message ${messageId}:`, JSON.stringify(details, null, 2));
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
