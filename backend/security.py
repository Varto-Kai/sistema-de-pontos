import os
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt

SECRET_KEY = os.getenv("TANGERINO_SECRET_KEY", "tangerino-core-super-secret-key-mtp-671-2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

class SecurityEngine:
    """
    Motor puro de Criptografia, Hashing de Senhas e Emissão/Validação de JWT
    em conformidade com as diretrizes de Highest Seam e RBAC.
    """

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
    def create_refresh_token(data: Dict[str, Any]) -> str:
        to_encode = data.copy()
        now = datetime.now(timezone.utc)
        expire = now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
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
