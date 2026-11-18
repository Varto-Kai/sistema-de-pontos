export const TOTEM_ADMIN_PIN_STORAGE_KEY = 'kairos_totem_admin_pin';
export const DEFAULT_MAINTENANCE_PIN = '6710';
export const GESTURE_TAP_THRESHOLD = 5;
export const GESTURE_WINDOW_MS = 3000;

export interface SecretTapState {
  triggered: boolean;
  timestamps: number[];
}

export interface MaintenancePinOptions {
  envPin?: string;
  storage?: Pick<Storage, 'getItem'>;
}

export interface EndpointPromptContext {
  isNative: boolean;
  hasSavedUrl: boolean;
  envBaseUrl?: string;
}

function getDefaultStorage(): Storage | undefined {
  try {
    return typeof globalThis.localStorage !== 'undefined' ? globalThis.localStorage : undefined;
  } catch {
    return undefined;
  }
}

function getEnvAdminPin(): string {
  try {
    const metaEnv = (import.meta as unknown as { env?: Record<string, string | undefined> }).env;
    return metaEnv?.VITE_TOTEM_ADMIN_PIN || '';
  } catch {
    return '';
  }
}

/**
 * Registra um toque na zona administrativa e dispara quando atingir
 * `requiredTaps` dentro de `windowMs`.
 */
export function registerSecretTap(
  timestamps: number[],
  now: number,
  requiredTaps: number = GESTURE_TAP_THRESHOLD,
  windowMs: number = GESTURE_WINDOW_MS
): SecretTapState {
  const recent = timestamps.filter(ts => now - ts <= windowMs);
  recent.push(now);

  if (recent.length >= requiredTaps) {
    return { triggered: true, timestamps: [] };
  }

  return { triggered: false, timestamps: recent };
}

export function getMaintenanceAdminPin(options: MaintenancePinOptions = {}): string {
  const storage = options.storage ?? getDefaultStorage();
  const storedPin = storage?.getItem(TOTEM_ADMIN_PIN_STORAGE_KEY)?.trim();
  if (storedPin) return storedPin;

  const envPin = options.envPin !== undefined ? options.envPin.trim() : getEnvAdminPin().trim();
  if (envPin) return envPin;

  return DEFAULT_MAINTENANCE_PIN;
}

export function verifyMaintenancePin(
  inputPin: string,
  options: MaintenancePinOptions = {}
): boolean {
  return inputPin.trim() === getMaintenanceAdminPin(options);
}

export function shouldPromptEndpointSetup(context: EndpointPromptContext): boolean {
  if (!context.isNative) return false;
  if (context.hasSavedUrl) return false;
  if (context.envBaseUrl && context.envBaseUrl.trim().length > 0) return false;
  return true;
}
