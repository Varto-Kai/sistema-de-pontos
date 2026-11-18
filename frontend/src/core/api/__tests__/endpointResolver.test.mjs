import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  TOTEM_API_URL_STORAGE_KEY,
  getApiBaseUrl,
  setApiBaseUrl,
  clearApiBaseUrl,
  buildApiUrl,
  hasSavedApiBaseUrl,
  testEndpointConnectivity,
} from '../endpointResolver.ts';

function createMemoryStorage(initial = {}) {
  const store = new Map(Object.entries(initial));
  return {
    getItem(key) {
      return store.has(key) ? store.get(key) : null;
    },
    setItem(key, value) {
      store.set(key, value);
    },
    removeItem(key) {
      store.delete(key);
    },
  };
}

describe('endpointResolver', () => {
  it('returns saved localStorage URL normalized without trailing slashes', () => {
    const storage = createMemoryStorage({
      [TOTEM_API_URL_STORAGE_KEY]: '  http://192.168.1.100:8000///  ',
    });

    const result = getApiBaseUrl({ storage, envBaseUrl: 'https://env.example.com' });
    assert.equal(result, 'http://192.168.1.100:8000');
  });

  it('falls back to envBaseUrl when localStorage has no saved URL', () => {
    const storage = createMemoryStorage();
    const result = getApiBaseUrl({ storage, envBaseUrl: 'https://api.kairos.local/' });
    assert.equal(result, 'https://api.kairos.local');
  });

  it('falls back to empty string (relative path) when neither localStorage nor envBaseUrl is set', () => {
    const storage = createMemoryStorage();
    const result = getApiBaseUrl({ storage, envBaseUrl: '' });
    assert.equal(result, '');
  });

  it('persists normalized URL with setApiBaseUrl and clears it with clearApiBaseUrl', () => {
    const storage = createMemoryStorage();

    const saved = setApiBaseUrl('http://10.0.0.5:8000/', storage);
    assert.equal(saved, 'http://10.0.0.5:8000');
    assert.equal(storage.getItem(TOTEM_API_URL_STORAGE_KEY), 'http://10.0.0.5:8000');
    assert.equal(hasSavedApiBaseUrl(storage), true);

    clearApiBaseUrl(storage);
    assert.equal(storage.getItem(TOTEM_API_URL_STORAGE_KEY), null);
    assert.equal(hasSavedApiBaseUrl(storage), false);
  });

  it('rejects invalid URLs without http/https scheme in setApiBaseUrl', () => {
    const storage = createMemoryStorage();
    assert.throws(() => setApiBaseUrl('192.168.1.10:8000', storage), /http:\/\/ ou https:\/\//i);
  });

  it('builds full API URLs from relative endpoints and leaves absolute URLs untouched', () => {
    const storage = createMemoryStorage({
      [TOTEM_API_URL_STORAGE_KEY]: 'http://192.168.1.50:8000',
    });

    assert.equal(
      buildApiUrl('/api/totem/heartbeat', { storage }),
      'http://192.168.1.50:8000/api/totem/heartbeat'
    );
    assert.equal(
      buildApiUrl('api/totem/heartbeat', { storage }),
      'http://192.168.1.50:8000/api/totem/heartbeat'
    );
    assert.equal(
      buildApiUrl('https://other.host/health', { storage }),
      'https://other.host/health'
    );
  });

  it('builds relative URLs when no base URL is configured', () => {
    const storage = createMemoryStorage();
    assert.equal(
      buildApiUrl('/api/totem/heartbeat', { storage, envBaseUrl: '' }),
      '/api/totem/heartbeat'
    );
  });

  it('tests endpoint connectivity against /api/health and reports ok or failure', async () => {
    const okFetch = async (input) => {
      assert.equal(String(input), 'http://192.168.1.50:8000/api/health');
      return new Response(JSON.stringify({ status: 'healthy' }), { status: 200 });
    };

    const okResult = await testEndpointConnectivity('http://192.168.1.50:8000/', okFetch);
    assert.equal(okResult.ok, true);
    assert.equal(okResult.status, 200);

    const failFetch = async () => {
      throw new Error('Network unreachable');
    };
    const failResult = await testEndpointConnectivity('http://192.168.1.50:8000', failFetch);
    assert.equal(failResult.ok, false);
    assert.match(failResult.error || '', /Network unreachable/);
  });
});
