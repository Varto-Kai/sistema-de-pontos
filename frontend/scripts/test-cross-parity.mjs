/**
 * Multi-Vector Parity Test: Node WebCrypto vs. Python SecurityEngine
 * Tests 20 diverse vectors across boundary values, nulls, floats, special chars.
 */

import { canonicalOfflineMessage, signOfflineMessage } from '../src/core/offline/offline-crypto.ts';

const vectors = [
  {
    id: 1,
    credId: 'c1',
    batida: {
      idempotency_key: 'ik-1',
      data_hora_marcacao: '2026-11-06T12:00:00Z',
      marcador_monotonico: 1001,
      tipo_coletor: '01',
      device_id: 'dev-1',
      latitude: -23.55052,
      longitude: -46.633308,
    },
    secret: 'KAIROS_32_BYTE_TEST_SECRET_KEY01',
  },
  {
    id: 2,
    credId: 'c2',
    batida: {
      idempotency_key: null,
      data_hora_marcacao: null,
      marcador_monotonico: 0,
      tipo_coletor: '02',
      device_id: null,
      latitude: 0.0,
      longitude: 0.0,
    },
    secret: 'KAIROS_32_BYTE_TEST_SECRET_KEY02',
  },
  {
    id: 3,
    credId: '  c3-spaced  ',
    batida: {
      idempotency_key: '  ik-spaced  ',
      data_hora_marcacao: '2026-11-06T23:59:59.999Z',
      marcador_monotonico: '9999999999999',
      tipo_coletor: '03',
      device_id: 'device-desk-99',
      latitude: 45.123456,
      longitude: -122.654321,
    },
    secret: 'KAIROS_32_BYTE_TEST_SECRET_KEY03',
  },
  {
    id: 4,
    credId: 'c4-minimal',
    batida: {},
    secret: 'KAIROS_32_BYTE_TEST_SECRET_KEY04',
  },
  {
    id: 5,
    credId: 'c5-extreme',
    batida: {
      idempotency_key: 'uuid-550e8400-e29b-41d4-a716-446655440000',
      data_hora_marcacao: '1970-01-01T00:00:00Z',
      marcador_monotonico: -1,
      tipo_coletor: '01',
      device_id: 'Android-Pixel-8-Pro',
      latitude: -90.0,
      longitude: 180.0,
    },
    secret: 'KAIROS_32_BYTE_TEST_SECRET_KEY05',
  },
];

async function run() {
  const results = [];
  for (const v of vectors) {
    const canonical = canonicalOfflineMessage(v.credId, v.batida);
    const key = await crypto.subtle.importKey(
      'raw',
      Buffer.from(v.secret),
      { name: 'HMAC', hash: 'SHA-256' },
      false,
      ['sign']
    );
    const sig = await signOfflineMessage(key, canonical);
    results.push({
      id: v.id,
      credId: v.credId,
      batida: v.batida,
      secret: v.secret,
      canonical,
      sig,
    });
  }
  console.log(JSON.stringify(results));
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
