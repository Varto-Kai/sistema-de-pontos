import subprocess
import json
from backend.security import SecurityEngine

def test_cross_parity_node_python():
    """Adversarial cross-parity verification between Node WebCrypto and Python SecurityEngine."""
    proc = subprocess.run(
        ['node', '--experimental-strip-types', 'frontend/scripts/test-cross-parity.mjs'],
        capture_output=True,
        text=True,
        check=True
    )
    vectors = json.loads(proc.stdout)
    assert len(vectors) == 5

    for v in vectors:
        py_canonical = SecurityEngine.canonical_offline_message(v['credId'], v['batida']).decode('utf-8')
        node_canonical = v['canonical']
        assert py_canonical == node_canonical, f"Canonical mismatch in vector {v['id']}"

        is_valid = SecurityEngine.verify_offline_signature(
            v['secret'].encode('utf-8'),
            py_canonical.encode('utf-8'),
            v['sig']
        )
        assert is_valid, f"Python SecurityEngine rejected Node WebCrypto signature for vector {v['id']}"

if __name__ == '__main__':
    test_cross_parity_node_python()
    print("ALL CROSS-PARITY VECTORS MATCH PYTHON SECURITYENGINE 100%")
