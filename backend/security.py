import os
import hashlib
import hmac
import base64
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt

ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()
_DEV_DEFAULT_SECRET = "kairos-dev-only-secret-key-not-for-production"
_KNOWN_WEAK_SECRETS = {
    _DEV_DEFAULT_SECRET,
    "kairos-core-super-secret-key-mtp-671-2026",
    "kairos_jwt_super_secret_key_2026_change_in_prod",
    "troque-por-uma-chave-segura-gerada-com-secrets-token-hex-32",
}
_KNOWN_WEAK_SECRET_SHA256 = {
    "e1b200e40176c69cee7c679ce071ea7a4bf319af4dd40b7dbb0fbb7132ebf197",
}

def is_production_env() -> bool:
    return os.getenv("ENVIRONMENT", "development").lower() not in ("development", "test")

_raw_secret = (os.getenv("KAIROS_SECRET_KEY") or "").strip()

if ENVIRONMENT not in ("development", "test"):
    _secret_sha256 = hashlib.sha256(_raw_secret.encode("utf-8")).hexdigest() if _raw_secret else ""
    if (
        not _raw_secret
        or _raw_secret in _KNOWN_WEAK_SECRETS
        or _secret_sha256 in _KNOWN_WEAK_SECRET_SHA256
        or len(_raw_secret) < 32
    ):
        raise RuntimeError(
            "Configuracao Critica de Seguranca: KAIROS_SECRET_KEY deve ser definida com valor seguro (>= 32 caracteres) e nao padrao em ambiente de producao."
        )
    SECRET_KEY = _raw_secret
else:
    SECRET_KEY = _raw_secret or _DEV_DEFAULT_SECRET

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7
OFFLINE_CREDENTIAL_TTL_HOURS = int(os.getenv("KAIROS_OFFLINE_TTL_HOURS", "72"))

class SecurityEngine:
    """
    Motor puro de Criptografia, Hashing de Senhas e Emissão/Validação de JWT
    em conformidade com as diretrizes de Highest Seam e RBAC.
    """
    OFFLINE_CREDENTIAL_TTL_HOURS: int = OFFLINE_CREDENTIAL_TTL_HOURS

    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> str:
        """Gera hash PBKDF2-HMAC-SHA256 seguro com 100.000 iterações."""
        if not salt:
            salt = secrets.token_hex(16)
        pwd_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000
        ).hex()
        return f"{salt}${pwd_hash}"

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verifica a senha informada contra o hash armazenado."""
        try:
            salt, stored_hash = hashed_password.split("$")
            computed_hash = hashlib.pbkdf2_hmac(
                'sha256',
                plain_password.encode('utf-8'),
                salt.encode('utf-8'),
                100000
            ).hex()
            return secrets.compare_digest(stored_hash, computed_hash)
        except Exception:
            return False

    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        now = datetime.now(timezone.utc)
        expire = now + (expires_delta if expires_delta else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
        to_encode.update({
            "exp": expire,
            "iat": now,
            "type": "access"
        })
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    @staticmethod
    def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        now = datetime.now(timezone.utc)
        expire = now + (expires_delta if expires_delta else timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
        to_encode.update({
            "exp": expire,
            "iat": now,
            "type": "refresh"
        })
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    @staticmethod
    def decode_token(token: str) -> Dict[str, Any]:
        """Decodifica e valida assinatura e expiração do JWT."""
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

    @staticmethod
    def mask_cpf(cpf: str) -> str:
        """Mascaramento de identificador pessoal para conformidade com a LGPD."""
        clean = "".join([c for c in cpf if c.isdigit()]).zfill(11)
        return f"***.{clean[3:6]}.{clean[6:9]}-**"

    @staticmethod
    def derive_offline_secret(credencial_id: str, colaborador_id: int, device_id: str) -> bytes:
        """Deriva deterministicamente o segredo de assinatura para a credencial offline usando a SECRET_KEY."""
        msg = f"offline:{credencial_id}:{colaborador_id}:{device_id}".encode("utf-8")
        return hmac.new(SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).digest()

    @staticmethod
    def canonical_offline_message(credencial_id: str, batida: Any) -> bytes:
        """
        Gera a representação canônica normalizada v1 da batida para assinatura offline.
        Campos ordenados estritamente, separados por quebra de linha ('\\n').
        """
        def _get_val(obj, key):
            if isinstance(obj, dict):
                val = obj.get(key)
            else:
                val = getattr(obj, key, None)
            return "" if val is None else str(val).strip()

        parts = [
            "v1",
            str(credencial_id).strip(),
            _get_val(batida, "idempotency_key"),
            _get_val(batida, "data_hora_marcacao"),
            _get_val(batida, "marcador_monotonico"),
            _get_val(batida, "tipo_coletor"),
            _get_val(batida, "device_id"),
            _get_val(batida, "latitude"),
            _get_val(batida, "longitude"),
        ]
        return "\n".join(parts).encode("utf-8")

    @staticmethod
    def sign_offline_message(secret: bytes, message: bytes) -> str:
        """Assina a mensagem canônica com HMAC-SHA256 e retorna em Base64."""
        sig = hmac.new(secret, message, hashlib.sha256).digest()
        return base64.b64encode(sig).decode("ascii")

    @staticmethod
    def verify_offline_signature(secret: bytes, message: bytes, assinatura_b64: str) -> bool:
        """Verifica a assinatura offline HMAC-SHA256 em tempo constante."""
        try:
            expected = hmac.new(secret, message, hashlib.sha256).digest()
            received = base64.b64decode(assinatura_b64)
            return secrets.compare_digest(expected, received)
        except Exception:
            return False

class RateLimiter:
    """
    Controle em memória de taxa de requisições de autenticação por IP/Conta.
    Protege contra ataques de força bruta e credential stuffing (OWASP ASVS).
    """
    MAX_ATTEMPTS: int = 5
    LOCKOUT_SECONDS: int = 60
    _attempts: Dict[str, list] = {}
    _lockouts: Dict[str, datetime] = {}

    @classmethod
    def check_rate_limit(cls, identifier: str) -> tuple[bool, int]:
        """
        Verifica se o identificador (IP ou e-mail) está bloqueado.
        Retorna (permitido: bool, segundos_restantes: int).
        """
        now = datetime.now()
        # Verificar se está em período de bloqueio
        if identifier in cls._lockouts:
            unlock_time = cls._lockouts[identifier]
            if now < unlock_time:
                remaining = int((unlock_time - now).total_seconds()) + 1
                return False, remaining
            else:
                # Período de bloqueio expirou: limpa histórico
                del cls._lockouts[identifier]
                cls._attempts.pop(identifier, None)

        return True, 0

    @classmethod
    def record_failure(cls, identifier: str) -> tuple[bool, int]:
        """
        Registra tentativa falha. Se atingir o limite, ativa bloqueio temporário.
        """
        now = datetime.now()
        attempts = cls._attempts.setdefault(identifier, [])
        # Filtrar tentativas ocorridas na última janela
        attempts = [t for t in attempts if (now - t).total_seconds() < cls.LOCKOUT_SECONDS]
        attempts.append(now)
        cls._attempts[identifier] = attempts

        if len(attempts) >= cls.MAX_ATTEMPTS:
            unlock_time = now + timedelta(seconds=cls.LOCKOUT_SECONDS)
            cls._lockouts[identifier] = unlock_time
            cls._attempts.pop(identifier, None)
            return False, cls.LOCKOUT_SECONDS

        return True, 0

    @classmethod
    def reset(cls, identifier: str):
        """Reseta contadores em caso de autenticação bem-sucedida."""
        cls._attempts.pop(identifier, None)
        cls._lockouts.pop(identifier, None)
