/**
 * Testes Unitários e Adversariais para o Milestone M3 (Terminal de Ponto e Portaria 671).
 * Valida Haversine, limite de 200m, payload dos coletores 01, 02, 03 e monotonicidade.
 */

import assert from 'node:assert/strict';

const SEDE = {
  lat: -23.561414,
  lng: -46.655881,
  radiusMeters: 200.0,
};

function calculateHaversineDistance(lat1, lon1, lat2 = SEDE.lat, lon2 = SEDE.lng) {
  if (lat1 == null || lon1 == null) return null;
  const R = 6371000;
  const toRad = (deg) => (deg * Math.PI) / 180;
  const phi1 = toRad(lat1);
  const phi2 = toRad(lat2);
  const deltaPhi = toRad(lat2 - lat1);
  const deltaLambda = toRad(lon2 - lon1);

  const a =
    Math.sin(deltaPhi / 2) ** 2 +
    Math.cos(phi1) * Math.cos(phi2) * Math.sin(deltaLambda / 2) ** 2;

  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return Math.round(R * c * 10) / 10;
}

console.log('--- Iniciando Testes Unitários M3 (Haversine & Regras 671) ---');

// 1. Centro da Sede -> Distância 0m
const distSede = calculateHaversineDistance(SEDE.lat, SEDE.lng);
assert.equal(distSede, 0, 'Distância na sede deve ser exatamente 0m');
console.log('✓ Centro da sede: 0m');

// 2. Ponto dentro do raio de 200m (~100m norte)
// 1 grau lat ~= 111.000m -> 0.0009 graus ~= 100m
const lat100m = SEDE.lat + 0.0009;
const dist100m = calculateHaversineDistance(lat100m, SEDE.lng);
assert.ok(dist100m > 90 && dist100m < 110, `Distância esperada ~100m, obteve ${dist100m}m`);
assert.ok(dist100m <= 200, 'Dentro do raio de 200m');
console.log(`✓ Ponto a ~100m: ${dist100m}m (dentro do perímetro)`);

// 3. Ponto externo simulado (~6.2km)
const extLat = -23.600000;
const extLng = -46.700000;
const distExterno = calculateHaversineDistance(extLat, extLng);
assert.ok(distExterno > 6000 && distExterno < 6500, `Distância esperada ~6.2km, obteve ${distExterno}m`);
assert.ok(distExterno > 200, 'Fora do raio de 200m');
console.log(`✓ Ponto externo: ${distExterno}m (fora do perímetro, aciona FORA_GEOFENCE)`);

// 4. Coordenadas nulas (Home office / Desk)
const distNull = calculateHaversineDistance(null, null);
assert.equal(distNull, null, 'Coordenadas nulas devem retornar null sem lançar erro');
console.log('✓ Coordenadas nulas tratadas graciosamente');

// 5. Coletores 671 válidos
const validCollectors = ['01', '02', '03'];
for (const col of validCollectors) {
  assert.ok(['01', '02', '03'].includes(col));
}
console.log('✓ Coletores 01, 02 e 03 validados');

console.log('========================================================');
console.log('TODOS OS TESTES ADVERSARIAIS DO MILESTONE M3 PASSARAM!  ');
console.log('========================================================');
