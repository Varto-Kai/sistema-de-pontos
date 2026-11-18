import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  isDevFaceSimulatorEnabled,
  generateSyntheticFaceFrame,
} from '../devFaceSimulator.ts';

describe('devFaceSimulator', () => {
  it('enables simulator only when import.meta.env.DEV, VITE_DEV_MODE === "true", or simulacao=true query param is present', () => {
    assert.equal(isDevFaceSimulatorEnabled({ isDev: true, viteDevMode: undefined }, ''), true);
    assert.equal(isDevFaceSimulatorEnabled({ isDev: false, viteDevMode: 'true' }, ''), true);
    assert.equal(isDevFaceSimulatorEnabled({ isDev: true, viteDevMode: 'false' }, ''), true);
    assert.equal(isDevFaceSimulatorEnabled({ isDev: false, viteDevMode: 'false' }, ''), false);
    assert.equal(isDevFaceSimulatorEnabled({ isDev: false, viteDevMode: undefined }, ''), false);
    assert.equal(
      isDevFaceSimulatorEnabled({ isDev: false, viteDevMode: 'false' }, '?simulacao=true'),
      true
    );
    assert.equal(
      isDevFaceSimulatorEnabled({ isDev: false, viteDevMode: 'false' }, '?foo=1&simulacao=true'),
      true
    );
    assert.equal(
      isDevFaceSimulatorEnabled({ isDev: false, viteDevMode: 'false' }, '?simulacao=false'),
      false
    );
  });

  it('generates a synthetic JPEG frame using canvas when 2D context is available', () => {
    let toDataUrlArgs = null;
    const mockCtx = {
      fillStyle: '',
      strokeStyle: '',
      lineWidth: 0,
      fillRect() {},
      beginPath() {},
      ellipse() {},
      arc() {},
      fill() {},
      stroke() {},
    };
    const mockCanvas = {
      width: 0,
      height: 0,
      getContext(type) {
        return type === '2d' ? mockCtx : null;
      },
      toDataURL(mime, quality) {
        toDataUrlArgs = { mime, quality };
        return 'data:image/jpeg;base64,/9j/SYNTHETIC_CANVAS_FRAME';
      },
    };

    const frame = generateSyntheticFaceFrame(mockCanvas);
    assert.equal(frame, 'data:image/jpeg;base64,/9j/SYNTHETIC_CANVAS_FRAME');
    assert.equal(mockCanvas.width, 320);
    assert.equal(mockCanvas.height, 240);
    assert.deepEqual(toDataUrlArgs, { mime: 'image/jpeg', quality: 0.85 });
  });

  it('falls back to a valid non-spoof JPEG data URI when canvas is unavailable', () => {
    const frame = generateSyntheticFaceFrame(null);
    assert.ok(frame.startsWith('data:image/jpeg;base64,'));
    const lower = frame.toLowerCase();
    assert.equal(lower.includes('spoof'), false);
    assert.equal(lower.includes('fake'), false);
    assert.equal(lower.includes('foto_estatica'), false);
  });
});
