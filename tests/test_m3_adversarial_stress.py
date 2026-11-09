# -*- coding: utf-8 -*-
"""
Milestone M3 Adversarial Stress & Boundary Verification Test Suite (Pytest)
Validates:
1. Haversine Geodesic Math Stress (boundary 199m, 200m, 201m, antipodes, poles, nulls, TypeScript/Python parity)
2. Portaria 671 Non-Blocking Punch Law (outside geofence, mock location, new device never rejected)
3. Collector Selector Payload Compatibility ('01' App, '02' Web, '03' Desk with null coordinates)
4. Non-repudiation & LGPD Art. 62 Data Minimized Coordinates
"""

import math
import subprocess
import json
import os
import uuid
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.domains.rep_p import calcular_distancia_haversine
from backend.database import get_connection

SEDE_LAT = -23.561414
SEDE_LNG = -46.655881
EARTH_RADIUS = 6371000.0


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def colab_token(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "colaborador@tangerino.com.br", "senha": "colab123"}
    )
    assert res.status_code == 200, f"Falha login: {res.text}"
    return res.json()["access_token"]


# ==============================================================================
# 1. Haversine Geodesic Math Stress & Parity
# ==============================================================================

class TestHaversineGeodesicMathStress:
    """Stress tests geodesic distance calculation at mathematical and geographic boundaries."""

    def test_center_of_sede_exact_zero(self):
        dist = calcular_distancia_haversine(SEDE_LAT, SEDE_LNG, SEDE_LAT, SEDE_LNG)
        assert dist == 0.0

    def test_boundary_199m_four_cardinal_directions(self):
        """Points at 199m North, South, East, West must be strictly < 200m."""
        d = 199.0
        # Delta lat for North/South
        d_lat_deg = (d / EARTH_RADIUS) * (180.0 / math.pi)
        # Delta lng for East/West
        cos_lat = math.cos(math.radians(SEDE_LAT))
        d_lng_deg = (d / (EARTH_RADIUS * cos_lat)) * (180.0 / math.pi)

        points = {
            "North_199m": (SEDE_LAT + d_lat_deg, SEDE_LNG),
            "South_199m": (SEDE_LAT - d_lat_deg, SEDE_LNG),
            "East_199m": (SEDE_LAT, SEDE_LNG + d_lng_deg),
            "West_199m": (SEDE_LAT, SEDE_LNG - d_lng_deg),
        }

        for name, (lat, lng) in points.items():
            dist = calcular_distancia_haversine(lat, lng, SEDE_LAT, SEDE_LNG)
            assert dist == pytest.approx(199.0, abs=0.2), f"{name} failed: got {dist}"
            assert dist <= 200.0, f"{name} was expected inside 200m perimeter, got {dist}"

    def test_boundary_201m_four_cardinal_directions(self):
        """Points at 201m North, South, East, West must be strictly > 200m."""
        d = 201.0
        d_lat_deg = (d / EARTH_RADIUS) * (180.0 / math.pi)
        cos_lat = math.cos(math.radians(SEDE_LAT))
        d_lng_deg = (d / (EARTH_RADIUS * cos_lat)) * (180.0 / math.pi)

        points = {
            "North_201m": (SEDE_LAT + d_lat_deg, SEDE_LNG),
            "South_201m": (SEDE_LAT - d_lat_deg, SEDE_LNG),
            "East_201m": (SEDE_LAT, SEDE_LNG + d_lng_deg),
            "West_201m": (SEDE_LAT, SEDE_LNG - d_lng_deg),
        }

        for name, (lat, lng) in points.items():
            dist = calcular_distancia_haversine(lat, lng, SEDE_LAT, SEDE_LNG)
            assert dist == pytest.approx(201.0, abs=0.2), f"{name} failed: got {dist}"
            assert dist > 200.0, f"{name} was expected outside 200m perimeter, got {dist}"

    def test_boundary_simulated_externo(self):
        """Externo coordinates (-23.600000, -46.700000) ~6.2km away."""
        dist = calcular_distancia_haversine(-23.600000, -46.700000, SEDE_LAT, SEDE_LNG)
        assert 6200.0 < dist < 6300.0
        assert dist > 200.0

    def test_exact_200m_boundary_inclusive(self):
        """A point at exactly 200.0m is inclusive within perimeter."""
        d = 200.0
        d_lat_deg = (d / EARTH_RADIUS) * (180.0 / math.pi)
        lat_200 = SEDE_LAT + d_lat_deg
        dist = calcular_distancia_haversine(lat_200, SEDE_LNG, SEDE_LAT, SEDE_LNG)
        assert dist == pytest.approx(200.0, abs=0.1)
        # Check TypeScript evaluates <= 200.0 as true
        js_check = f"""
        import {{ isWithinPerimeter }} from './frontend/src/features/ponto/utils/haversine.ts';
        console.log(isWithinPerimeter({dist}));
        """
        res = subprocess.run(
            ["node", "--experimental-strip-types", "-e", js_check],
            capture_output=True,
            text=True,
            check=True
        )
        assert res.stdout.strip() == "true"

    def test_null_and_missing_coordinates(self):
        """Null coordinates must return None without raising exceptions."""
        assert calcular_distancia_haversine(None, None, SEDE_LAT, SEDE_LNG) is None
        assert calcular_distancia_haversine(SEDE_LAT, None, SEDE_LAT, SEDE_LNG) is None
        assert calcular_distancia_haversine(None, SEDE_LNG, SEDE_LAT, SEDE_LNG) is None
        assert calcular_distancia_haversine(SEDE_LAT, SEDE_LNG, None, SEDE_LNG) is None
        assert calcular_distancia_haversine(SEDE_LAT, SEDE_LNG, SEDE_LAT, None) is None

    def test_extreme_geodesic_points(self):
        """Poles and antipodes must calculate cleanly without domain or math errors."""
        # North Pole
        dist_np = calcular_distancia_haversine(90.0, 0.0, SEDE_LAT, SEDE_LNG)
        assert dist_np == pytest.approx(12627000.0, abs=15000.0)

        # South Pole
        dist_sp = calcular_distancia_haversine(-90.0, 0.0, SEDE_LAT, SEDE_LNG)
        assert dist_sp == pytest.approx(7388000.0, abs=15000.0)

        # Antipode: (-SEDE_LAT, SEDE_LNG + 180) -> maximum possible distance on sphere (~half circumference = pi * R ~= 20,015,087m)
        antipode_lat = -SEDE_LAT
        antipode_lng = SEDE_LNG + 180.0
        dist_anti = calcular_distancia_haversine(antipode_lat, antipode_lng, SEDE_LAT, SEDE_LNG)
        expected_max = math.pi * EARTH_RADIUS
        assert dist_anti == pytest.approx(expected_max, abs=2.0)

    def test_node_typescript_haversine_parity(self):
        """Executes frontend/src/features/ponto/utils/haversine.ts via Node 26 and validates exact parity."""
        test_points = [
            {"lat": SEDE_LAT, "lng": SEDE_LNG},
            {"lat": SEDE_LAT + 0.00178989, "lng": SEDE_LNG},  # ~199m
            {"lat": SEDE_LAT + 0.00180788, "lng": SEDE_LNG},  # ~201m
            {"lat": -23.600000, "lng": -46.700000},          # ~6.2km
            {"lat": 0.0, "lng": 0.0},
            {"lat": 90.0, "lng": 0.0},
            {"lat": None, "lng": None},
        ]

        js_script = f"""
        import {{ calculateHaversineDistance, isWithinPerimeter, SEDE_COORDINATES }} from './frontend/src/features/ponto/utils/haversine.ts';
        const points = {json.dumps(test_points)};
        const results = points.map(p => ({{
            distance: calculateHaversineDistance(p.lat, p.lng),
            inside: isWithinPerimeter(calculateHaversineDistance(p.lat, p.lng))
        }}));
        console.log(JSON.stringify(results));
        """

        result = subprocess.run(
            ["node", "--experimental-strip-types", "-e", js_script],
            capture_output=True,
            text=True,
            check=True
        )
        node_results = json.loads(result.stdout.strip())

        for p, node_res in zip(test_points, node_results):
            py_dist = calcular_distancia_haversine(p["lat"], p["lng"], SEDE_LAT, SEDE_LNG)
            if py_dist is None:
                assert node_res["distance"] is None
                assert node_res["inside"] is False
            else:
                assert node_res["distance"] == pytest.approx(py_dist, abs=0.2)
                assert node_res["inside"] == (py_dist <= 200.0)


# ==============================================================================
# 2. Portaria 671 Non-Blocking Law Verification
# ==============================================================================

class TestPortaria671NonBlockingLaw:
    """Portaria 671 mandates that punches outside geofence or with suspicious flags must NEVER be rejected."""

    def test_punch_outside_perimeter_never_blocked(self, client, colab_token):
        # 6.2km outside
        payload = {
            "senha": "colab123",
            "tipo_coletor": "02",
            "latitude": -23.600000,
            "longitude": -46.700000,
            "precisao_gps": 15.0
        }
        res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
        assert res.status_code == 200, f"Punch outside perimeter rejected with {res.status_code}: {res.text}"
        data = res.json()
        assert data["sucesso"] is True
        assert data["comprovante"]["nsr"] > 0
        assert data["comprovante"]["geolocalizacao"]["distancia_sede_metros"] > 200.0
        assert data["comprovante"]["geolocalizacao"]["dentro_cerca"] is False
        assert "FORA_GEOFENCE" in (data.get("alerta_auditoria") or "")

    def test_punch_mock_location_detected_never_blocked(self, client, colab_token):
        # Even if spoofing is detected, Portaria 671 forbids dropping the punch
        payload = {
            "senha": "colab123",
            "tipo_coletor": "01",
            "latitude": SEDE_LAT,
            "longitude": SEDE_LNG,
            "mock_location_detected": True
        }
        res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
        assert res.status_code == 200
        data = res.json()
        assert data["sucesso"] is True
        assert "LOCALIZACAO_SUSPEITA" in (data.get("alerta_auditoria") or "")

    def test_punch_unknown_device_never_blocked(self, client, colab_token):
        # New unrecognized device ID is recorded with DISPOSITIVO_NOVO alert
        payload = {
            "senha": "colab123",
            "tipo_coletor": "01",
            "latitude": SEDE_LAT,
            "longitude": SEDE_LNG,
            "device_id": f"unrecognized-device-{uuid.uuid4()}"
        }
        res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
        assert res.status_code == 200
        data = res.json()
        assert data["sucesso"] is True
        assert "DISPOSITIVO_NOVO" in (data.get("alerta_auditoria") or "")

    def test_ui_button_remains_enabled_outside_geofence(self):
        """Verifies that PunchClockPage.tsx does not disable #btn-registrar-ponto based on geofence."""
        page_path = os.path.join("frontend", "src", "features", "ponto", "pages", "PunchClockPage.tsx")
        with open(page_path, "r", encoding="utf-8") as f:
            code = f.read()

        # Check button definition
        btn_idx = code.find('id="btn-registrar-ponto"')
        assert btn_idx != -1, "Button #btn-registrar-ponto not found in PunchClockPage.tsx"
        button_tag = code[btn_idx:btn_idx + 300]
        assert "disabled" not in button_tag, "Punch button must never be disabled by geofence"


# ==============================================================================
# 3. Collector Selector Payload Compatibility
# ==============================================================================

class TestCollectorSelectorPayloadCompatibility:
    """Verifies that collectors '01' (App), '02' (Web), '03' (Desk) are accepted and preserved."""

    def test_collector_01_app_payload(self, client, colab_token):
        payload = {
            "senha": "colab123",
            "tipo_coletor": "01",
            "tipo_marcador": "01",
            "latitude": SEDE_LAT,
            "longitude": SEDE_LNG,
            "precisao_gps": 5.0
        }
        res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
        assert res.status_code == 200
        comp = res.json()["comprovante"]
        assert "Aplicativo Mobile" in comp["coletor"]
        assert comp["indicador_conexao"] == "0"

    def test_collector_02_web_payload(self, client, colab_token):
        payload = {
            "senha": "colab123",
            "tipo_coletor": "02",
            "tipo_marcador": "02",
            "latitude": SEDE_LAT,
            "longitude": SEDE_LNG,
            "precisao_gps": 12.0
        }
        res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
        assert res.status_code == 200
        comp = res.json()["comprovante"]
        assert "Navegador Web" in comp["coletor"]

    def test_collector_03_desk_with_null_coords(self, client, colab_token):
        payload = {
            "senha": "colab123",
            "tipo_coletor": "03",
            "tipo_marcador": "03",
            "latitude": None,
            "longitude": None,
            "precisao_gps": None
        }
        res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
        assert res.status_code == 200
        comp = res.json()["comprovante"]
        assert "Desktop" in comp["coletor"]
        assert comp["geolocalizacao"]["latitude"] is None
        assert comp["geolocalizacao"]["distancia_sede_metros"] is None

    def test_sequential_collectors_chains_nsr_and_hash(self, client, colab_token):
        """Sequential punches across collectors 01 -> 02 -> 03 produce strictly sequential NSRs and valid SHA-256 chain."""
        collectors = ["01", "02", "03"]
        last_nsr = None
        last_hash = None

        for c in collectors:
            payload = {
                "senha": "colab123",
                "tipo_coletor": c,
                "tipo_marcador": c,
                "latitude": SEDE_LAT,
                "longitude": SEDE_LNG,
                "idempotency_key": f"adversarial-chain-{c}-{uuid.uuid4()}"
            }
            res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
            assert res.status_code == 200
            comp = res.json()["comprovante"]
            nsr = comp["nsr"]
            curr_hash = comp["hash_sha256"]
            prev_hash = comp["hash_anterior"]

            if last_nsr is not None:
                assert nsr == last_nsr + 1, f"Expected monotonic NSR {last_nsr + 1}, got {nsr}"
                assert prev_hash == last_hash, f"Hash chain broken between punches: {prev_hash} != {last_hash}"

            last_nsr = nsr
            last_hash = curr_hash

    def test_art62_isento_ponto_lgpd_gps_stripping(self, client, colab_token):
        """Under CLT Art. 62 (isento de ponto), GPS data is stripped for LGPD compliance and FORA_GEOFENCE is never raised."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE colaboradores SET isento_ponto = 1 WHERE id = 1;")
        conn.commit()
        conn.close()

        try:
            payload = {
                "senha": "colab123",
                "tipo_coletor": "02",
                "latitude": -23.600000,
                "longitude": -46.700000,
                "precisao_gps": 15.0
            }
            res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
            assert res.status_code == 200
            comp = res.json()["comprovante"]
            # Coordinates stripped
            assert comp["geolocalizacao"]["latitude"] is None
            assert comp["geolocalizacao"]["longitude"] is None
            assert comp["geolocalizacao"]["distancia_sede_metros"] is None
            # Alert FORA_GEOFENCE must NOT be present
            assert "FORA_GEOFENCE" not in (res.json().get("alerta_auditoria") or "")
        finally:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("UPDATE colaboradores SET isento_ponto = 0 WHERE id = 1;")
            conn.commit()
            conn.close()


# ==============================================================================
# 4. Security & Non-Repudiation Negative Testing
# ==============================================================================

class TestSecurityAndNonRepudiationNegative:
    """Verifies non-repudiation password checks and authentication boundaries."""

    def test_empty_password_fails(self, client, colab_token):
        res = client.post(
            "/api/ponto/registrar",
            json={"senha": "", "tipo_coletor": "02"},
            headers={"Authorization": f"Bearer {colab_token}"}
        )
        assert res.status_code == 422  # Pydantic validation error: min_length=1

    def test_incorrect_password_fails_401(self, client, colab_token):
        res = client.post(
            "/api/ponto/registrar",
            json={"senha": "wrongpassword999", "tipo_coletor": "02"},
            headers={"Authorization": f"Bearer {colab_token}"}
        )
        assert res.status_code == 401
        assert "Senha incorreta" in res.json()["detail"]

    def test_missing_auth_header_fails_401(self, client):
        res = client.post(
            "/api/ponto/registrar",
            json={"senha": "colab123", "tipo_coletor": "02"}
        )
        assert res.status_code == 401
