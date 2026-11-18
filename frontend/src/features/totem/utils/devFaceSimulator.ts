const FALLBACK_SYNTHETIC_JPEG =
  'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=';

export interface DevSimulatorEnv {
  DEV?: boolean;
  VITE_DEV_MODE?: string;
  isDev?: boolean;
  viteDevMode?: string;
}

export interface CanvasLike {
  width: number;
  height: number;
  getContext: (contextId: '2d') => CanvasRenderingContext2D | null;
  toDataURL: (type?: string, quality?: number) => string;
}

/**
 * Determines whether the dev-mode facial frame simulator should be active.
 * Never enabled in production unless VITE_DEV_MODE is explicitly set to 'true'
 * or the URL query string contains `simulacao=true`.
 */
export function isDevFaceSimulatorEnabled(
  env?: DevSimulatorEnv,
  search?: string
): boolean {
  const targetEnv: DevSimulatorEnv | undefined =
    env ??
    (import.meta as unknown as { env?: DevSimulatorEnv }).env;
  const targetSearch =
    search !== undefined
      ? search
      : typeof window !== 'undefined'
        ? window.location?.search ?? ''
        : '';

  const hasSimulacaoParam = new URLSearchParams(targetSearch).get('simulacao') === 'true';

  return Boolean(
    hasSimulacaoParam ||
      targetEnv?.DEV ||
      targetEnv?.isDev ||
      targetEnv?.VITE_DEV_MODE === 'true' ||
      targetEnv?.viteDevMode === 'true'
  );
}

/**
 * Generates a synthetic JPEG facial frame using an HTML5 canvas (or fallback data URI)
 * for testing the /api/totem/reconhecer-e-registrar flow without a physical webcam.
 */
export function generateSyntheticFaceFrame(canvas?: CanvasLike | null): string {
  const targetCanvas: CanvasLike | null =
    canvas ??
    (typeof document !== 'undefined' ? document.createElement('canvas') : null);

  if (!targetCanvas) {
    return FALLBACK_SYNTHETIC_JPEG;
  }

  targetCanvas.width = 320;
  targetCanvas.height = 240;
  const ctx = targetCanvas.getContext('2d');
  if (!ctx) {
    return FALLBACK_SYNTHETIC_JPEG;
  }

  ctx.fillStyle = '#0A101D';
  ctx.fillRect(0, 0, 320, 240);

  // Synthetic face oval and landmarks
  ctx.fillStyle = '#131E33';
  ctx.strokeStyle = '#38BDF8';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.ellipse(160, 120, 64, 84, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = '#38BDF8';
  ctx.beginPath();
  ctx.arc(136, 102, 6, 0, Math.PI * 2);
  ctx.arc(184, 102, 6, 0, Math.PI * 2);
  ctx.fill();

  ctx.beginPath();
  ctx.arc(160, 134, 24, 0.15 * Math.PI, 0.85 * Math.PI);
  ctx.stroke();

  return targetCanvas.toDataURL('image/jpeg', 0.85);
}
