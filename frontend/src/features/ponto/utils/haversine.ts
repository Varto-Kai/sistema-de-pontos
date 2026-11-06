/**
 * Utilitários Geodésicos de Haversine & Coordenadas da Sede.
 * Conformidade com a Portaria 671 / Raio de 200m da Sede.
 */

export const SEDE_COORDINATES = {
  lat: -23.561414,
  lng: -46.655881,
  radiusMeters: 200.0,
  address: 'Av. Paulista, 1000 - Bela Vista, São Paulo - SP',
  cep: '01310-100',
} as const;

export const SIMULATED_LOCATIONS = {
  sede: {
    lat: -23.561414,
    lng: -46.655881,
    accuracy: 10.0,
    label: 'Sede (Av. Paulista, 1000)',
    description: 'Dentro do raio regulamentar de 200m (0m)',
  },
  externo: {
    lat: -23.600000,
    lng: -46.700000,
    accuracy: 15.0,
    label: 'Perímetro Externo (Home Office / Externo)',
    description: '~6.2km da sede • Alerta FORA_GEOFENCE',
  },
} as const;

/**
 * Calcula a distância geodésica em metros entre dois pontos geográficos
 * utilizando a fórmula de Haversine com o raio médio da Terra (R = 6.371.000m).
 */
export function calculateHaversineDistance(
  lat1: number | null | undefined,
  lon1: number | null | undefined,
  lat2: number = SEDE_COORDINATES.lat,
  lon2: number = SEDE_COORDINATES.lng
): number | null {
  if (lat1 === null || lat1 === undefined || lon1 === null || lon1 === undefined) {
    return null;
  }

  const R = 6371000; // Raio médio da Terra em metros
  const toRad = (deg: number) => (deg * Math.PI) / 180;

  const phi1 = toRad(lat1);
  const phi2 = toRad(lat2);
  const deltaPhi = toRad(lat2 - lat1);
  const deltaLambda = toRad(lon2 - lon1);

  const a =
    Math.sin(deltaPhi / 2) ** 2 +
    Math.cos(phi1) * Math.cos(phi2) * Math.sin(deltaLambda / 2) ** 2;

  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  const distance = R * c;

  // Arredonda para 1 casa decimal
  return Math.round(distance * 10) / 10;
}

/**
 * Avalia se a distância calculada está dentro do perímetro regulamentar (200m).
 */
export function isWithinPerimeter(
  distanceMeters: number | null,
  thresholdMeters: number = SEDE_COORDINATES.radiusMeters
): boolean {
  if (distanceMeters === null) return false;
  return distanceMeters <= thresholdMeters;
}
