import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  DEFAULT_MAINTENANCE_PIN,
  GESTURE_TAP_THRESHOLD,
  GESTURE_WINDOW_MS,
  registerSecretTap,
  getMaintenanceAdminPin,
  verifyMaintenancePin,
  shouldPromptEndpointSetup,
} from '../kioskMaintenance.ts';

function createMemoryStorage(initial = {}) {
  const store = new Map(Object.entries(initial));
  return {
    getItem(key) {
      return store.has(key) ? store.get(key) : null;
    },
  };
}

describe('kioskMaintenance', () => {
  it('triggers only on 5 rapid taps within the 3-second window and resets after trigger', () => {
    let state = { triggered: false, timestamps: [] };
    const t0 = 10_000;

    for (let i = 0; i < GESTURE_TAP_THRESHOLD - 1; i++) {
      state = registerSecretTap(state.timestamps, t0 + i * 250);
      assert.equal(state.triggered, false);
      assert.equal(state.timestamps.length, i + 1);
    }

    state = registerSecretTap(state.timestamps, t0 + 1000);
    assert.equal(state.triggered, true);
    assert.deepEqual(state.timestamps, []);
  });

  it('expires old taps outside the gesture window', () => {
    let state = { triggered: false, timestamps: [] };
    const t0 = 10_000;

    state = registerSecretTap(state.timestamps, t0);
    state = registerSecretTap(state.timestamps, t0 + 100);
    state = registerSecretTap(state.timestamps, t0 + 200);
    state = registerSecretTap(state.timestamps, t0 + 300);

    // Jump past GESTURE_WINDOW_MS so the previous 4 taps expire
    state = registerSecretTap(state.timestamps, t0 + GESTURE_WINDOW_MS + 500);
    assert.equal(state.triggered, false);
    assert.equal(state.timestamps.length, 1);
  });

  it('verifies maintenance PIN against storage override, env override, or default PIN', () => {
    assert.equal(getMaintenanceAdminPin({ storage: createMemoryStorage(), envPin: '' }), DEFAULT_MAINTENANCE_PIN);
    assert.equal(verifyMaintenancePin(DEFAULT_MAINTENANCE_PIN, { storage: createMemoryStorage(), envPin: '' }), true);
    assert.equal(verifyMaintenancePin('0000', { storage: createMemoryStorage(), envPin: '' }), false);

    const envResult = verifyMaintenancePin('9988', { storage: createMemoryStorage(), envPin: '9988' });
    assert.equal(envResult, true);

    const storageResult = verifyMaintenancePin('4321', {
      storage: createMemoryStorage({ kairos_totem_admin_pin: '4321' }),
      envPin: '9988',
    });
    assert.equal(storageResult, true);
  });

  it('prompts endpoint setup automatically only in native runtime when no endpoint is configured', () => {
    assert.equal(
      shouldPromptEndpointSetup({ isNative: true, hasSavedUrl: false, envBaseUrl: '' }),
      true
    );
    assert.equal(
      shouldPromptEndpointSetup({ isNative: true, hasSavedUrl: true, envBaseUrl: '' }),
      false
    );
    assert.equal(
      shouldPromptEndpointSetup({ isNative: true, hasSavedUrl: false, envBaseUrl: 'http://10.0.0.1:8000' }),
      false
    );
    assert.equal(
      shouldPromptEndpointSetup({ isNative: false, hasSavedUrl: false, envBaseUrl: '' }),
      false
    );
  });
});
