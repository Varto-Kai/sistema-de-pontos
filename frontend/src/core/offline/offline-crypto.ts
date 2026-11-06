/**
 * Motor Criptográfico Client-Side para Operações Offline (WebCrypto nativo).
 * Conforme ADR-004 e TASK-044 (Portaria 671 / Não-Repúdio sem persistência de senha).
 */

export interface SealedSecret {
  salt: string; // hex
  iv: string; // hex
  ciphertext: string; // base64
}

export interface StoredOfflineCredential {
  credencial_id: string;
  colaborador_id: number;
  device_id: string;
  expira_em: string;
  sealed: SealedSecret;
}

// Helpers de codificação
function hexToBytes(hex: string): Uint8Array {
  const bytes = new Uint8Array(hex.length / 2);
  for (let i = 0; i < bytes.length; i++) {
    bytes[i] = parseInt(hex.substr(i * 2, 2), 16);
  }
  return bytes;
}

function bytesToHex(bytes: Uint8Array): string {
  return Array.from(bytes)
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

function base64ToBytes(b64: string): Uint8Array {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) {
    bytes[i] = bin.charCodeAt(i);
  }
  return bytes;
}

function bytesToBase64(bytes: Uint8Array): string {
  let bin = '';
  for (let i = 0; i < bytes.length; i++) {
    bin += String.fromCharCode(bytes[i]);
  }
  return btoa(bin);
}

const encoder = new TextEncoder();

/**
 * Deriva uma chave AES-GCM (256 bits) da senha usando PBKDF2 com HMAC-SHA256.
 */
async function deriveAesKey(senha: string, salt: Uint8Array): Promise<CryptoKey> {
  const passKey = await crypto.subtle.importKey(
    'raw',
    encoder.encode(senha),
    'PBKDF2',
    false,
    ['deriveKey']
  );

  return crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: salt as unknown as BufferSource,
      iterations: 100000,
      hash: 'SHA-256',
    },
    passKey,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt', 'decrypt']
  );
}

/**
 * Cifra o segredo recebido do backend (em base64) usando chave derivada da senha.
 * A senha NUNCA é armazenada.
 */
export async function sealSecret(senha: string, segredoB64: string): Promise<SealedSecret> {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const aesKey = await deriveAesKey(senha, salt);
  const secretBytes = base64ToBytes(segredoB64);

  const encrypted = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv: iv as unknown as BufferSource },
    aesKey,
    secretBytes as unknown as BufferSource
  );

  return {
    salt: bytesToHex(salt),
    iv: bytesToHex(iv),
    ciphertext: bytesToBase64(new Uint8Array(encrypted)),
  };
}

/**
 * Tenta decifrar o segredo usando a senha informada no momento da batida.
 * Se a senha estiver errada, a autenticação AES-GCM falha e lança erro.
 * Em sucesso, retorna a CryptoKey pronta para assinatura HMAC-SHA256.
 */
export async function openSecret(senha: string, sealed: SealedSecret): Promise<CryptoKey> {
  const salt = hexToBytes(sealed.salt);
  const iv = hexToBytes(sealed.iv);
  const ciphertext = base64ToBytes(sealed.ciphertext);
  const aesKey = await deriveAesKey(senha, salt);

  try {
    const decrypted = await crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: iv as unknown as BufferSource },
      aesKey,
      ciphertext as unknown as BufferSource
    );

    return await crypto.subtle.importKey(
      'raw',
      decrypted,
      { name: 'HMAC', hash: 'SHA-256' },
      false,
      ['sign']
    );
  } catch {
    throw new Error('Senha incorreta. Confirme suas credenciais para registrar o ponto.');
  }
}

/**
 * Gera a mensagem canônica normalizada v1 da batida para assinatura offline.
 * Deve coincidir estritamente com `SecurityEngine.canonical_offline_message` do backend.
 */
export function canonicalOfflineMessage(
  credencialId: string,
  batida: {
    idempotency_key?: string | null;
    data_hora_marcacao?: string | null;
    marcador_monotonico?: string | number | null;
    tipo_coletor?: string | null;
    device_id?: string | null;
    latitude?: number | null;
    longitude?: number | null;
  }
): string {
  const val = (v: any) => (v === undefined || v === null ? '' : String(v).trim());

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

/**
 * Assina a mensagem canônica com HMAC-SHA256 e retorna em Base64.
 */
export async function signOfflineMessage(key: CryptoKey, message: string): Promise<string> {
  const msgBytes = encoder.encode(message);
  const sig = await crypto.subtle.sign('HMAC', key, msgBytes as unknown as BufferSource);
  return bytesToBase64(new Uint8Array(sig));
}

