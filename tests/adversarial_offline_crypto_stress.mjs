/**
 * Adversarial Stress Test Suite: WebCrypto Sealing/Unsealing & Monotonic Sequence
 * Challenger M3-2
 */

import assert from 'node:assert/strict';
import {
  sealSecret,
  openSecret,
  canonicalOfflineMessage,
  signOfflineMessage
} from '../frontend/src/core/offline/offline-crypto.ts';
import {
  nextMonotonicSequence,
  MONOTONIC_COUNTER_KEY
} from '../frontend/src/core/offline/offline-queue-store.ts';

// Setup minimal localStorage mock in Node global if missing
if (typeof globalThis.localStorage === 'undefined' || !globalThis.localStorage?.getItem) {
  const store = new Map();
  globalThis.localStorage = {
    getItem: (k) => store.get(k) ?? null,
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
    clear: () => store.clear(),
  };
}

async function runAdversarialCryptoTests() {
  console.log('=== TEST SUITE 1: WebCrypto AES-GCM/PBKDF2 Sealing & Unsealing Stress ===');

  const testSecret = Buffer.from('TEST_SECRET_KEY_FOR_M3_VERIF!012').toString('base64');
  const validPassword = 'SenhaForte#2026_Contingencia!';

  // 1. Happy path: Seal and Open with correct password
  const sealed = await sealSecret(validPassword, testSecret);
  assert.ok(sealed.salt && sealed.salt.length === 32, 'Salt must be 16 bytes (32 hex chars)');
  assert.ok(sealed.iv && sealed.iv.length === 24, 'IV must be 12 bytes (24 hex chars)');
  assert.ok(sealed.ciphertext && sealed.ciphertext.length > 0, 'Ciphertext must be non-empty base64');

  const key = await openSecret(validPassword, sealed);
  assert.ok(key, 'Key must be recovered on correct password');

  const dummyMsg = canonicalOfflineMessage('cred-01', {
    idempotency_key: 'ik-test-1',
    data_hora_marcacao: '2026-11-06T18:00:00-03:00',
    marcador_monotonico: 1001,
    tipo_coletor: '01',
    device_id: 'dev-stress-1',
    latitude: -23.5614,
    longitude: -46.6558,
  });
  const sig = await signOfflineMessage(key, dummyMsg);
  assert.ok(sig && sig.length > 20, 'Signature generated successfully from recovered key');
  console.log('  [PASS] Happy path: seal, unseal, and sign offline message');

  // 2. Entropy check: 10 calls produce 10 unique salts, IVs, ciphertexts
  const salts = new Set();
  const ivs = new Set();
  const ciphertexts = new Set();
  for (let i = 0; i < 10; i++) {
    const s = await sealSecret(validPassword, testSecret);
    salts.add(s.salt);
    ivs.add(s.iv);
    ciphertexts.add(s.ciphertext);
  }
  assert.equal(salts.size, 10, 'All 10 salts must be cryptographically random and unique');
  assert.equal(ivs.size, 10, 'All 10 IVs must be cryptographically random and unique');
  assert.equal(ciphertexts.size, 10, 'All 10 ciphertexts must be unique due to random IV/salt');
  console.log('  [PASS] Entropy check: 10/10 unique salts, IVs, and ciphertexts');

  // 3. Wrong password rejection stress
  const wrongPasswords = [
    'SenhaForte#2026_Contingencia',      // Missing trailing exclamation mark
    'senhaforte#2026_contingencia!',     // All lowercase
    ' SENHAFORTE#2026_CONTINGENCIA! ',   // Leading/trailing whitespace
    'SenhaForte#2026_Contingencia! ',    // Trailing space
    'SenhaForte#2026_Contingencia.',     // Period instead of exclamation
    '123456',                            // Trivial password
    '',                                  // Empty string
  ];

  for (const wrongPass of wrongPasswords) {
    let failed = false;
    try {
      await openSecret(wrongPass, sealed);
    } catch (err) {
      failed = true;
      assert.equal(err.message, 'Senha incorreta. Confirme suas credenciais para registrar o ponto.');
    }
    assert.ok(failed, `openSecret must fail for wrong password: "${wrongPass}"`);
  }
  console.log(`  [PASS] Wrong password rejection: ${wrongPasswords.length}/${wrongPasswords.length} rejected with proper error message`);

  // 4. Ciphertext & GCM Tag Tampering
  // 4a. Corrupt 1 byte in ciphertext
  const rawBytes = Buffer.from(sealed.ciphertext, 'base64');
  rawBytes[0] ^= 0x01; // flip 1 bit
  const tamperedCiphertext = rawBytes.toString('base64');
  let tamperCaught = false;
  try {
    await openSecret(validPassword, { ...sealed, ciphertext: tamperedCiphertext });
  } catch (err) {
    tamperCaught = true;
  }
  assert.ok(tamperCaught, 'Tampered ciphertext must fail AES-GCM tag verification');
  console.log('  [PASS] Tampered ciphertext rejected by AES-GCM tag authentication');

  // 4b. Corrupt IV
  const ivArr = sealed.iv.split('');
  ivArr[0] = ivArr[0] === 'a' ? 'b' : 'a';
  const tamperedIv = ivArr.join('');
  let ivCaught = false;
  try {
    await openSecret(validPassword, { ...sealed, iv: tamperedIv });
  } catch (err) {
    ivCaught = true;
  }
  assert.ok(ivCaught, 'Tampered IV must fail AES-GCM decryption');
  console.log('  [PASS] Tampered IV rejected');

  // 4c. Corrupt Salt
  const saltArr = sealed.salt.split('');
  saltArr[0] = saltArr[0] === '0' ? '1' : '0';
  const tamperedSalt = saltArr.join('');
  let saltCaught = false;
  try {
    await openSecret(validPassword, { ...sealed, salt: tamperedSalt });
  } catch (err) {
    saltCaught = true;
  }
  assert.ok(saltCaught, 'Tampered salt must derive wrong key and fail AES-GCM decryption');
  console.log('  [PASS] Tampered salt rejected');

  // 5. Extreme inputs: long passwords and high unicode
  const unicodePass = 'P@sswörd_🔒_Pontø_Br@sil_2026_🇧🇷_SãoPaulo';
  const sealedUnicode = await sealSecret(unicodePass, testSecret);
  const keyUnicode = await openSecret(unicodePass, sealedUnicode);
  assert.ok(keyUnicode, 'High unicode password must seal and unseal properly');
  console.log('  [PASS] High-unicode password handling (emojis, accents, symbols)');

  const longPass = 'LongSecretPassword!'.repeat(200); // 4000 chars
  const sealedLong = await sealSecret(longPass, testSecret);
  const keyLong = await openSecret(longPass, sealedLong);
  assert.ok(keyLong, 'Long 4000-char password must seal and unseal properly');
  console.log('  [PASS] Long password handling (4000 characters)');

  console.log('\n=== TEST SUITE 2: Monotonic Sequence Generator Stress ===');

  localStorage.clear();

  // 1. 1000 consecutive sequence generation
  const count = 1000;
  const seqs = [];
  const counters = [];
  for (let i = 0; i < count; i++) {
    const s = nextMonotonicSequence();
    seqs.push(s);
    const match = s.match(/^MONO-(\d+)-/);
    assert.ok(match, `Sequence must match pattern MONO-\\d+-... : got ${s}`);
    counters.push(parseInt(match[1], 10));
  }

  // Verify uniqueness
  const uniqueSet = new Set(seqs);
  assert.equal(uniqueSet.size, count, `All ${count} generated monotonic sequences must be distinct`);

  // Verify strictly incrementing counter numbers: 1001, 1002, ..., 2000
  for (let i = 0; i < count; i++) {
    const expected = 1001 + i;
    assert.equal(counters[i], expected, `Counter index ${i} must be ${expected}, got ${counters[i]}`);
    if (i > 0) {
      assert.ok(counters[i] > counters[i - 1], `Counter must strictly increase: ${counters[i]} > ${counters[i - 1]}`);
    }
  }
  console.log(`  [PASS] Strictly monotonic sequence: 1000 consecutive items from 1001 to 2000`);

  // 2. Corrupted localStorage recovery test
  localStorage.setItem(MONOTONIC_COUNTER_KEY, 'CORRUPTED_STRING_VALUE');
  const recovered1 = nextMonotonicSequence();
  assert.ok(recovered1.startsWith('MONO-1001-'), `Corrupted value should gracefully fall back to 1001: got ${recovered1}`);

  localStorage.setItem(MONOTONIC_COUNTER_KEY, 'NaN');
  const recovered2 = nextMonotonicSequence();
  assert.ok(recovered2.startsWith('MONO-1001-'), `NaN value should gracefully fall back to 1001: got ${recovered2}`);
  console.log('  [PASS] Graceful recovery from corrupted / non-numeric localStorage state');

  console.log('\n======================================================');
  console.log('ALL ADVERSARIAL CRYPTO & MONOTONIC TESTS PASSED 100%! ');
  console.log('======================================================');
}

runAdversarialCryptoTests().catch((err) => {
  console.error('TEST SUITE FAILED:', err);
  process.exit(1);
});
