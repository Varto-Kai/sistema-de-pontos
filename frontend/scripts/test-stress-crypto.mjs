/**
 * Cryptographic Stress Test Suite for offline-crypto.ts
 * Exercises WebCrypto PBKDF2, AES-GCM 256, and HMAC-SHA256 under extreme loads,
 * edge cases, boundary inputs, and tampering attempts.
 */

import {
  sealSecret,
  openSecret,
  canonicalOfflineMessage,
  signOfflineMessage,
} from '../src/core/offline/offline-crypto.ts';

let failures = [];
let totalAssertions = 0;

function assert(condition, message) {
  totalAssertions++;
  if (!condition) {
    failures.push(message);
    console.error(`  FAIL: ${message}`);
  }
}

console.log('====================================================');
console.log('OFFLINE CRYPTO STRESS HARNESS — MILESTONE M1');
console.log('====================================================');

async function runTests() {
  // 1. Passphrase Variations Stress Test
  console.log('\n--- Test 1: Passphrase Variations & Boundary Lengths ---');

  const passphrases = [
    { name: 'Standard alphanumeric', pass: 'MinhaSenhaForte2026!' },
    { name: 'Single character', pass: 'x' },
    { name: 'Empty string', pass: '' },
    { name: 'Long 1KB passphrase', pass: 'A'.repeat(1024) },
    { name: 'Very long 8KB passphrase', pass: 'K'.repeat(8192) },
    {
      name: 'Complex Multibyte Unicode & Emojis',
      pass: '🔒Kairós-Ponto-2026!🔑_ação_Portaria671_тест_日本語_مرحبا',
    },
    { name: 'Whitespace & Control chars', pass: '  \t  spaces and tabs \n and newlines  ' },
    { name: 'Special punctuation chars', pass: `!@#$%^&*()_+-=[]{}|;':",./<>?` },
  ];

  const standardSecretBytes = Buffer.from('TEST_SECRET_KEY_32_BYTES_EXACT!');
  const standardSecretB64 = standardSecretBytes.toString('base64');

  for (const { name, pass } of passphrases) {
    const t0 = performance.now();
    try {
      const sealed = await sealSecret(pass, standardSecretB64);
      assert(
        typeof sealed.salt === 'string' && sealed.salt.length === 32, // 16 bytes hex = 32 chars
        `[${name}] sealed.salt must be 32-char hex string (got length ${sealed.salt?.length})`
      );
      assert(
        typeof sealed.iv === 'string' && sealed.iv.length === 24, // 12 bytes hex = 24 chars
        `[${name}] sealed.iv must be 24-char hex string (got length ${sealed.iv?.length})`
      );
      assert(
        typeof sealed.ciphertext === 'string' && sealed.ciphertext.length > 0,
        `[${name}] sealed.ciphertext must be non-empty base64 string`
      );

      // Decrypt with correct password
      const cryptoKey = await openSecret(pass, sealed);
      assert(cryptoKey instanceof CryptoKey, `[${name}] openSecret must return a CryptoKey instance`);
      assert(cryptoKey.algorithm.name === 'HMAC', `[${name}] CryptoKey algorithm must be HMAC`);

      // Verify HMAC signature matches direct HMAC with standardSecretBytes
      const testMsg = 'canonical-test-message';
      const sigFromOpened = await signOfflineMessage(cryptoKey, testMsg);

      const directKey = await crypto.subtle.importKey(
        'raw',
        standardSecretBytes,
        { name: 'HMAC', hash: 'SHA-256' },
        false,
        ['sign']
      );
      const directSig = await signOfflineMessage(directKey, testMsg);

      assert(
        sigFromOpened === directSig,
        `[${name}] Signature mismatch between recovered key and direct key!`
      );

      const elapsed = (performance.now() - t0).toFixed(1);
      console.log(`  PASS: [${name}] round-trip verified (${elapsed}ms)`);
    } catch (err) {
      assert(false, `[${name}] threw unexpected error: ${err.message}`);
    }
  }

  // 2. Payload Size Stress Test
  console.log('\n--- Test 2: Payload Size Variations ---');

  const testPass = 'SecureMasterPass#2026';
  const payloadSizes = [
    { label: '1 byte', size: 1 },
    { label: '16 bytes (128-bit key)', size: 16 },
    { label: '32 bytes (256-bit key - standard Portaria 671)', size: 32 },
    { label: '64 bytes (512-bit key)', size: 64 },
    { label: '1 KB payload', size: 1024 },
    { label: '64 KB payload', size: 65536 },
    { label: '256 KB payload', size: 262144 },
  ];

  for (const { label, size } of payloadSizes) {
    const rawBytes = Buffer.alloc(size, 0x42);
    const rawB64 = rawBytes.toString('base64');
    const t0 = performance.now();

    try {
      const sealed = await sealSecret(testPass, rawB64);
      const recoveredKey = await openSecret(testPass, sealed);
      assert(
        recoveredKey instanceof CryptoKey,
        `[${label}] openSecret returned valid CryptoKey`
      );
      const elapsed = (performance.now() - t0).toFixed(1);
      console.log(`  PASS: [${label}] sealed & opened successfully (${elapsed}ms)`);
    } catch (err) {
      assert(false, `[${label}] failed: ${err.message}`);
    }
  }

  // 2.1 Boundary: Zero-length secret payload rejection
  try {
    const sealedEmpty = await sealSecret(testPass, '');
    await openSecret(testPass, sealedEmpty);
    assert(false, 'openSecret should reject 0-length secret because WebCrypto forbids 0-length HMAC keys');
  } catch (err) {
    console.log('  PASS: [0 bytes (empty)] correctly rejected as unsupported by WebCrypto HMAC import');
  }

  // 3. Cryptographic Tampering, Wrong Passwords & Rejection Robustness
  console.log('\n--- Test 3: Tampering & Rejection Robustness ---');

  const validPass = 'CorrectPassword#1';
  const sealed = await sealSecret(validPass, standardSecretB64);

  // Wrong password rejection
  try {
    await openSecret('WrongPassword#2', sealed);
    assert(false, 'openSecret should have rejected wrong password!');
  } catch (err) {
    assert(
      err.message === 'Senha incorreta. Confirme suas credenciais para registrar o ponto.',
      `Wrong password must produce friendly error message, got: ${err.message}`
    );
    console.log('  PASS: Wrong password correctly rejected with friendly message');
  }

  // Tampered ciphertext (flipped single character in base64)
  try {
    const corruptCiphertext =
      sealed.ciphertext.slice(0, 5) +
      (sealed.ciphertext[5] === 'A' ? 'B' : 'A') +
      sealed.ciphertext.slice(6);
    await openSecret(validPass, { ...sealed, ciphertext: corruptCiphertext });
    assert(false, 'openSecret should have rejected tampered ciphertext!');
  } catch (err) {
    assert(
      err.message === 'Senha incorreta. Confirme suas credenciais para registrar o ponto.',
      `Tampered ciphertext must fail authentication, got: ${err.message}`
    );
    console.log('  PASS: Tampered ciphertext successfully detected and rejected');
  }

  // Truncated ciphertext
  try {
    const truncated = sealed.ciphertext.slice(0, 16);
    await openSecret(validPass, { ...sealed, ciphertext: truncated });
    assert(false, 'openSecret should have rejected truncated ciphertext!');
  } catch (err) {
    console.log('  PASS: Truncated ciphertext successfully rejected');
  }

  // Tampered IV
  try {
    const corruptIv = (parseInt(sealed.iv.slice(0, 2), 16) ^ 0xff)
      .toString(16)
      .padStart(2, '0') + sealed.iv.slice(2);
    await openSecret(validPass, { ...sealed, iv: corruptIv });
    assert(false, 'openSecret should have rejected corrupted IV!');
  } catch (err) {
    console.log('  PASS: Corrupted IV successfully rejected');
  }

  // Tampered Salt
  try {
    const corruptSalt = (parseInt(sealed.salt.slice(0, 2), 16) ^ 0xff)
      .toString(16)
      .padStart(2, '0') + sealed.salt.slice(2);
    await openSecret(validPass, { ...sealed, salt: corruptSalt });
    assert(false, 'openSecret should have rejected corrupted Salt!');
  } catch (err) {
    console.log('  PASS: Corrupted Salt successfully rejected');
  }

  // 4. canonicalOfflineMessage & Python Parity Stress Test
  console.log('\n--- Test 4: canonicalOfflineMessage Boundary & Parity ---');

  const testCases = [
    {
      name: 'Full normal payload',
      credId: '00000000-0000-0000-0000-000000000001',
      batida: {
        idempotency_key: 'idemp-1234',
        data_hora_marcacao: '2026-11-06T15:30:00-03:00',
        marcador_monotonico: 1730900000000,
        tipo_coletor: '01',
        device_id: 'dev-001',
        latitude: -23.561414,
        longitude: -46.655881,
      },
      expectedLines: [
        'v1',
        '00000000-0000-0000-0000-000000000001',
        'idemp-1234',
        '2026-11-06T15:30:00-03:00',
        '1730900000000',
        '01',
        'dev-001',
        '-23.561414',
        '-46.655881',
      ],
    },
    {
      name: 'All null / undefined fields',
      credId: 'cred-999',
      batida: {
        idempotency_key: null,
        data_hora_marcacao: undefined,
        marcador_monotonico: null,
        tipo_coletor: null,
        device_id: undefined,
        latitude: null,
        longitude: null,
      },
      expectedLines: ['v1', 'cred-999', '', '', '', '', '', '', ''],
    },
    {
      name: 'Zero values for coordinates & monotonic marker',
      credId: 'cred-zero',
      batida: {
        idempotency_key: 'k',
        data_hora_marcacao: 'dt',
        marcador_monotonico: 0,
        tipo_coletor: '02',
        device_id: 'd',
        latitude: 0,
        longitude: 0,
      },
      expectedLines: ['v1', 'cred-zero', 'k', 'dt', '0', '02', 'd', '0', '0'],
    },
    {
      name: 'Whitespace trimming behavior',
      credId: '  cred-with-spaces  ',
      batida: {
        idempotency_key: '  key-with-spaces  ',
        data_hora_marcacao: '  2026-11-06  ',
        marcador_monotonico: '  100  ',
        tipo_coletor: '  03  ',
        device_id: '  device-99  ',
        latitude: -23.5,
        longitude: -46.6,
      },
      expectedLines: ['v1', 'cred-with-spaces', 'key-with-spaces', '2026-11-06', '100', '03', 'device-99', '-23.5', '-46.6'],
    },
  ];

  for (const { name, credId, batida, expectedLines } of testCases) {
    const msg = canonicalOfflineMessage(credId, batida);
    const expected = expectedLines.join('\n');
    assert(
      msg === expected,
      `[${name}] canonical output mismatch:\nExpected:\n${expected}\nGot:\n${msg}`
    );
    console.log(`  PASS: [${name}] matches expected canonical string exactly`);
  }

  // 5. Signature Format & Invariance
  console.log('\n--- Test 5: signOfflineMessage Invariance & Format ---');

  const testKey = await crypto.subtle.importKey(
    'raw',
    standardSecretBytes,
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign']
  );

  const sig1 = await signOfflineMessage(testKey, 'sample message');
  const sig2 = await signOfflineMessage(testKey, 'sample message');
  assert(sig1 === sig2, 'HMAC signature must be deterministic');
  assert(sig1.length === 44, `Base64 HMAC-SHA256 signature must be 44 chars (got ${sig1.length})`);
  assert(
    /^[A-Za-z0-9+/]{43}=$/.test(sig1),
    `Signature must be valid Base64 string ending with '=': got '${sig1}'`
  );
  console.log(`  PASS: Deterministic 44-char base64 HMAC output: ${sig1}`);

  // Summary
  console.log('\n====================================================');
  console.log(`TOTAL STRESS ASSERTIONS: ${totalAssertions}`);
  console.log(`FAILURES: ${failures.length}`);
  console.log('====================================================');

  if (failures.length > 0) {
    process.exit(1);
  } else {
    console.log('✅ ALL CRYPTO STRESS TESTS PASSED');
    process.exit(0);
  }
}

runTests().catch((err) => {
  console.error('Fatal crash in stress tests:', err);
  process.exit(1);
});
