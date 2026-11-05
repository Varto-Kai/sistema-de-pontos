// Script de verificação de paridade criptográfica Node/WebCrypto x Python/FastAPI (ADR-004)
import { webcrypto } from 'node:crypto';
if (!globalThis.crypto) {
  globalThis.crypto = webcrypto;
}

function canonicalOfflineMessage(credencialId, batida) {
  const val = (v) => (v === undefined || v === null ? '' : String(v).trim());
  const parts = [
    'v1',
    String(credencialId).trim(),
    val(batida.idempotency_key),
    val(batida.data_hora_marcacao),
    val(batida.marcador_monotonico),
    val(batida.tipo_coletor),
    val(batida.device_id),
    val(batida.latitude),
    val(batida.longitude),
  ];
  return parts.join('\n');
}

async function signOfflineMessage(key, message) {
  const encoder = new TextEncoder();
  const msgBytes = encoder.encode(message);
  const sig = await crypto.subtle.sign('HMAC', key, msgBytes);
  return Buffer.from(sig).toString('base64');
}

async function testParity() {
  const cred_id = '00000000-0000-0000-0000-000000000001';
  const batida = {
    idempotency_key: 'fixed-idemp-key-1234',
    data_hora_marcacao: '2026-11-05T08:30:00-03:00',
    marcador_monotonico: '1730800000000',
    tipo_coletor: '02',
    device_id: 'device-fixed-xyz',
    latitude: -23.5614,
    longitude: -46.6558,
  };

  const canonical = canonicalOfflineMessage(cred_id, batida);
  const expectedCanonical = 'v1\n00000000-0000-0000-0000-000000000001\nfixed-idemp-key-1234\n2026-11-05T08:30:00-03:00\n1730800000000\n02\ndevice-fixed-xyz\n-23.5614\n-46.6558';
  if (canonical !== expectedCanonical) {
    throw new Error(`Canonical mismatch!\nExpected:\n${expectedCanonical}\nGot:\n${canonical}`);
  }

  const dummySecret = Buffer.from('KAIROS_FIXED_TEST_SECRET_32BYTES!').subarray(0, 32);
  const cryptoKey = await crypto.subtle.importKey(
    'raw',
    dummySecret,
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign']
  );

  const sigB64 = await signOfflineMessage(cryptoKey, canonical);
  const expectedSig = 'IHGx+84zpLWlujcs+0Ql6teH4Wr0bjuzUlvKq3rYHqg=';
  if (sigB64 !== expectedSig) {
    throw new Error(`Signature mismatch!\nExpected: ${expectedSig}\nGot: ${sigB64}`);
  }

  console.log('✅ PARIDADE CRIPTOGRÁFICA WEBCRYPTO / PYTHON CONFIRMADA: 100% IDÊNTICA');
}

testParity().catch((err) => {
  console.error('❌ Falha no teste de paridade:', err);
  process.exit(1);
});

