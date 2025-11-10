#!/usr/bin/env node
/**
 * example.js - loads the captured SDP sample (hundreds of TradeItem fields) and submits it as a draft.
 * Pass API_TOKEN or API_USER_EMAIL/API_PASSWORD just like the other scripts.
 */

const fs = require('node:fs');
const path = require('node:path');

const API_HOST = process.env.API_HOST ?? 'https://uat.gs1tradesync.dk:5443';
const API_TOKEN = process.env.API_TOKEN;
const API_USER_EMAIL = process.env.API_USER_EMAIL;
const API_PASSWORD = process.env.API_PASSWORD;
const DATA_RECIPIENT = process.env.DATA_RECIPIENT ?? '5712345000007';
const GTIN = process.env.GTIN;
const DATA_FILE =
  process.env.DATA_FILE ??
  path.join(__dirname, 'data', 'full-draft.json');

async function getToken() {
  if (API_TOKEN) {
    return API_TOKEN;
  }
  if (!API_USER_EMAIL || !API_PASSWORD) {
    throw new Error('Set API_TOKEN or API_USER_EMAIL/API_PASSWORD');
  }
  const resp = await fetch(`${API_HOST}/Account/Token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      UserEmail: API_USER_EMAIL,
      Password: API_PASSWORD,
    }),
  });
  if (!resp.ok) {
    throw new Error(`/Account/Token failed (${resp.status})`);
  }
  const text = await resp.text();
  return text.replace(/^"|"$/g, '');
}

async function main() {
  const token = await getToken();
  if (!fs.existsSync(DATA_FILE)) {
    throw new Error(`Data file not found: ${DATA_FILE}`);
  }
  const raw = JSON.parse(fs.readFileSync(DATA_FILE, 'utf8'));
  const tradeItemSource = raw?.TradeItem ?? raw?.DraftItem?.TradeItem;
  if (!tradeItemSource) {
    throw new Error('Data file does not contain TradeItem');
  }
  const tradeItemPayload = JSON.parse(JSON.stringify(tradeItemSource));
  if (GTIN) {
    tradeItemPayload.Gtin = GTIN;
  }
  const payload = {
    DraftItem: {
      Identifier: `Draft_${crypto.randomUUID()}`,
      DataRecipient: DATA_RECIPIENT,
      TradeItem: tradeItemPayload,
    },
  };

  console.log(
    `Submitting Draft/CreateOne with ${Object.keys(tradeItemPayload).length} top-level TradeItem modules`
  );

  const resp = await fetch(`${API_HOST}/CatalogueItem/Draft/CreateOne`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  const bodyText = await resp.text();
  if (!resp.ok) {
    throw new Error(`Draft/CreateOne failed (${resp.status}): ${bodyText}`);
  }
  const body = bodyText ? JSON.parse(bodyText) : {};
  console.dir(body, { depth: null, colors: true });

  if (body.RequestIdentifier) {
    const status = await fetch(`${API_HOST}/RequestStatus/Get`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        RequestIdentifier: body.RequestIdentifier,
        IncludeGs1Response: true,
      }),
    });
    const statusBody = await status.json();
    console.log('RequestStatus:', JSON.stringify(statusBody, null, 2));
  }
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
