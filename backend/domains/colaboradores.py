"""Domínio de Gestão de Colaboradores e Ciclo Contratual (Sprint 1 — TASK-088)."""
import json
import re
from datetime import date, datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field

from ..core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    ResourceNotFoundError,
)
from ..core.ports import ColaboradoresRepositoryPort, EmailSenderPort, IdentidadeRepositoryPort
from ..security import SecurityEngine
from .identidade import CriarConviteRequest, VALID_ROLES, solicitar_criacao_convite

VALID_CONTRATUAL_STATUSES = {"ATIVO", "FERIAS", "AFASTADO", "DESLIGADO"}
VALID_CONTRACT_TYPES = {"CLT", "ESTAGIO", "TEMPORARIO", "PJ_ISENTO", "APRENDIZ"}
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar_e_normalizar_cpf(cpf_raw: str) -> str:
    digits = re.sub(r"\D", "", str(cpf_raw or ""))
    if len(digits) != 11 or len(set(digits)) == 1:
        raise BusinessRuleError("CPF inválido. Informe 11 dígitos válidos.")

    for pos in (9, 10):
        total = sum(int(digits[i]) * ((pos + 1) - i) for i in range(pos))
        expected = (total * 10) % 11
        if expected == 10:
            expected = 0
        if int(digits[pos]) != expected:
            raise BusinessRuleError("CPF inválido: dígitos verificadores incorretos.")
    return digits


def _sanitize_colaborador_output(row: dict, viewer_role: str) -> dict:
    d = dict(row)
    d["cpf_mascarado"] = SecurityEngine.mask_cpf(d.get("cpf") or "")
    d["status_contratual"] = d.get("status_contratual") or "ATIVO"
    d["tipo_contrato"] = d.get("tipo_contrato") or "CLT"
    if viewer_role != "admin":
        d.pop("salario_base", None)
    return d


class ColaboradorCreateRequest(BaseModel):
    nome: str = Field(..., min_length=2, max_length=150)
    cpf: str = Field(..., min_length=11, max_length=18)
    matricula: Optional[str] = Field(None, max_length=40)
    email: Optional[str] = Field(None, max_length=150)
    pis: Optional[str] = Field(None, max_length=30)
    cargo: str = Field("Colaborador", min_length=2, max_length=100)
    departamento: str = Field("Operações", min_length=2, max_length=100)
    gestor_id: Optional[int] = None
    empresa_id: Optional[int] = None
    escala_tipo: str = Field("5x2", max_length=30)
    jornada_diaria_minutos: int = Field(480, ge=60, le=720)
    horario_entrada: str = Field("08:00", max_length=10)
    horario_saida_intervalo: Optional[str] = Field("12:00", max_length=10)
    horario_retorno_intervalo: Optional[str] = Field("13:00", max_length=10)
    horario_saida: str = Field("17:00", max_length=10)
    tolerancia_diaria_minutos: int = Field(10, ge=0, le=60)
    banco_horas_ativo: bool = True
    isento_ponto: bool = False
    genero: Optional[str] = Field(None, max_length=1)
    regra_escala_dominical: str = Field("AUTO", max_length=20)
    data_admissao: Optional[str] = Field(None, max_length=20)
    data_nascimento: Optional[str] = Field(None, max_length=20)
    telefone: Optional[str] = Field(None, max_length=30)
    salario_base: Optional[float] = Field(None, ge=0)
    tipo_contrato: str = Field("CLT", max_length=30)
    enviar_convite: bool = False
    role_convite: str = Field("colaborador", max_length=30)


class ColaboradorUpdateRequest(BaseModel):
    nome: Optional[str] = Field(None, min_length=2, max_length=150)
    email: Optional[str] = Field(None, max_length=150)
    pis: Optional[str] = Field(None, max_length=30)
    cargo: Optional[str] = Field(None, min_length=2, max_length=100)
    departamento: Optional[str] = Field(None, min_length=2, max_length=100)
    gestor_id: Optional[int] = None
    escala_tipo: Optional[str] = Field(None, max_length=30)
    jornada_diaria_minutos: Optional[int] = Field(None, ge=60, le=720)
    horario_entrada: Optional[str] = Field(None, max_length=10)
    horario_saida_intervalo: Optional[str] = Field(None, max_length=10)
    horario_retorno_intervalo: Optional[str] = Field(None, max_length=10)
    horario_saida: Optional[str] = Field(None, max_length=10)
    tolerancia_diaria_minutos: Optional[int] = Field(None, ge=0, le=60)
    banco_horas_ativo: Optional[bool] = None
    isento_ponto: Optional[bool] = None
    genero: Optional[str] = Field(None, max_length=1)
    regra_escala_dominical: Optional[str] = Field(None, max_length=20)
    data_admissao: Optional[str] = Field(None, max_length=20)
    data_nascimento: Optional[str] = Field(None, max_length=20)
    telefone: Optional[str] = Field(None, max_length=30)
    salario_base: Optional[float] = Field(None, ge=0)
    tipo_contrato: Optional[str] = Field(None, max_length=30)


class ColaboradorStatusRequest(BaseModel):
    status: str = Field(..., description="ATIVO, FERIAS, AFASTADO ou DESLIGADO")
    data_desligamento: Optional[str] = Field(None, max_length=20)
    motivo: Optional[str] = Field(None, max_length=300)


def _require_admin(user: dict) -> None:
    if user.get("role") != "admin":
        raise ForbiddenError("Ação restrita ao perfil Administrador / RH.")


def _validate_iso_date_optional(val: Optional[str], label: str) -> Optional[str]:
    if val is None or not str(val).strip():
        return None
    s = str(val).strip()[:10]
    try:
        datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        raise BusinessRuleError(f"{label} deve estar no formato YYYY-MM-DD.")
    return s


def listar_colaboradores_dominio(
    user: dict,
    repo: ColaboradoresRepositoryPort,
    status: Optional[str] = None,
    departamento: Optional[str] = None,
    busca: Optional[str] = None,
) -> List[dict]:
    if status and status.upper() != "TODOS" and status.upper() not in VALID_CONTRATUAL_STATUSES:
        raise BusinessRuleError(
            f"Status contratual inválido '{status}'. Permitidos: {sorted(VALID_CONTRATUAL_STATUSES)}."
        )
    rows = repo.listar_colaboradores_filtrados(
        role=user["role"],
        usuario_colaborador_id=user.get("colaborador_id"),
        status=status,
        departamento=departamento,
        busca=busca,
    )
    return [_sanitize_colaborador_output(r, user["role"]) for r in rows]


def criar_colaborador_dominio(
    req: ColaboradorCreateRequest,
    user: dict,
    repo: ColaboradoresRepositoryPort,
    identidade_repo: Optional[IdentidadeRepositoryPort] = None,
    email_sender: Optional[EmailSenderPort] = None,
    client_ip: str = "127.0.0.1",
) -> dict:
    _require_admin(user)
    cpf_limpo = validar_e_normalizar_cpf(req.cpf)

    if repo.buscar_colaborador_por_cpf(cpf_limpo):
        raise ConflictError("Já existe um colaborador cadastrado com este CPF.")

    email_norm = req.email.strip().lower() if req.email and req.email.strip() else None
    if email_norm and not _EMAIL_RE.match(email_norm):
        raise BusinessRuleError("E-mail corporativo inválido.")

    if req.enviar_convite:
        if not email_norm:
            raise BusinessRuleError("E-mail corporativo é obrigatório quando 'enviar_convite' está ativo.")
        if (req.role_convite or "colaborador").strip().lower() not in VALID_ROLES:
            raise BusinessRuleError(f"Role de convite inválida. Permitidas: {VALID_ROLES}.")

    tipo_contrato = (req.tipo_contrato or "CLT").strip().upper()
    if tipo_contrato not in VALID_CONTRACT_TYPES:
        raise BusinessRuleError(f"Tipo de contrato inválido. Permitidos: {sorted(VALID_CONTRACT_TYPES)}.")

    data_admissao = _validate_iso_date_optional(req.data_admissao, "data_admissao") or date.today().isoformat()
    data_nascimento = _validate_iso_date_optional(req.data_nascimento, "data_nascimento")

    matricula = (req.matricula or "").strip()
    if not matricula:
        matricula = f"MAT-{cpf_limpo[-6:]}"
        if repo.buscar_colaborador_por_matricula(matricula):
            matricula = f"{matricula}-{cpf_limpo[:4]}"
    elif repo.buscar_colaborador_por_matricula(matricula):
        raise ConflictError(f"Matrícula '{matricula}' já está em uso.")

    if req.gestor_id is not None and not repo.buscar_colaborador_detalhe(req.gestor_id):
        raise ResourceNotFoundError(f"Gestor ID {req.gestor_id} não encontrado.")

    empresa = repo.obter_empresa_padrao()
    empresa_id = req.empresa_id or int(empresa.get("id", 1))

    colab_id = repo.criar_colaborador({
        "empresa_id": empresa_id,
        "gestor_id": req.gestor_id,
        "nome": req.nome.strip(),
        "cpf": cpf_limpo,
        "pis": req.pis.strip() if req.pis else None,
        "matricula": matricula,
        "email": email_norm,
        "cargo": req.cargo.strip(),
        "departamento": req.departamento.strip(),
        "escala_tipo": req.escala_tipo.strip(),
        "jornada_diaria_minutos": req.jornada_diaria_minutos,
        "horario_entrada": req.horario_entrada,
        "horario_saida_intervalo": req.horario_saida_intervalo,
        "horario_retorno_intervalo": req.horario_retorno_intervalo,
        "horario_saida": req.horario_saida,
        "tolerancia_diaria_minutos": req.tolerancia_diaria_minutos,
        "banco_horas_ativo": 1 if req.banco_horas_ativo else 0,
        "isento_ponto": 1 if req.isento_ponto else 0,
        "genero": req.genero.upper() if req.genero else None,
        "regra_escala_dominical": req.regra_escala_dominical,
        "data_admissao": data_admissao,
        "data_nascimento": data_nascimento,
        "telefone": req.telefone.strip() if req.telefone else None,
        "status_contratual": "ATIVO",
        "salario_base": req.salario_base,
        "tipo_contrato": tipo_contrato,
    })

    convite_resultado = None
    if req.enviar_convite and identidade_repo is not None and email_sender is not None:
        convite_resultado = solicitar_criacao_convite(
            req=CriarConviteRequest(
                email=email_norm,
                role=req.role_convite,
                colaborador_id=colab_id,
            ),
            admin_user=user,
            repo=identidade_repo,
            email_sender=email_sender,
            client_ip=client_ip,
        )

    repo.registrar_auditoria_lgpd(
        usuario_id=user["id"],
        acao="COLABORADOR_CRIADO",
        tipo_recurso="colaboradores",
        recurso_id=str(colab_id),
        detalhes=json.dumps({
            "matricula": matricula,
            "departamento": req.departamento.strip(),
            "tipo_contrato": tipo_contrato,
            "enviar_convite": bool(req.enviar_convite),
        }),
        ip_origem=client_ip,
    )

    detalhe = repo.buscar_colaborador_detalhe(colab_id)
    out = _sanitize_colaborador_output(detalhe or {"id": colab_id, "cpf": cpf_limpo}, "admin")
    if convite_resultado is not None:
        out["convite"] = convite_resultado
    return out


def detalhar_colaborador_dominio(
    colaborador_id: int,
    user: dict,
    repo: ColaboradoresRepositoryPort,
) -> dict:
    row = repo.buscar_colaborador_detalhe(colaborador_id)
    if not row:
        raise ResourceNotFoundError(f"Colaborador ID {colaborador_id} não encontrado.")

    role = user.get("role")
    viewer_colab_id = user.get("colaborador_id")
    if role == "colaborador" and row["id"] != viewer_colab_id:
        raise ForbiddenError("Acesso restrito ao próprio perfil funcional.")
    if role == "gestor" and row["id"] != viewer_colab_id and row.get("gestor_id") != viewer_colab_id:
        raise ForbiddenError("Acesso restrito aos colaboradores sob sua gestão.")

    return _sanitize_colaborador_output(row, role)


def atualizar_colaborador_dominio(
    colaborador_id: int,
    req: ColaboradorUpdateRequest,
    user: dict,
    repo: ColaboradoresRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    _require_admin(user)
    atual = repo.buscar_colaborador_detalhe(colaborador_id)
    if not atual:
        raise ResourceNotFoundError(f"Colaborador ID {colaborador_id} não encontrado.")

    payload: dict[str, Any] = {}
    data_raw = req.model_dump(exclude_unset=True)
    if "email" in data_raw:
        em = data_raw["email"].strip().lower() if data_raw["email"] else None
        if em and not _EMAIL_RE.match(em):
            raise BusinessRuleError("E-mail corporativo inválido.")
        payload["email"] = em
    if "tipo_contrato" in data_raw and data_raw["tipo_contrato"] is not None:
        tc = data_raw["tipo_contrato"].strip().upper()
        if tc not in VALID_CONTRACT_TYPES:
            raise BusinessRuleError(f"Tipo de contrato inválido. Permitidos: {sorted(VALID_CONTRACT_TYPES)}.")
        payload["tipo_contrato"] = tc
    if "data_admissao" in data_raw:
        payload["data_admissao"] = _validate_iso_date_optional(data_raw["data_admissao"], "data_admissao")
    if "data_nascimento" in data_raw:
        payload["data_nascimento"] = _validate_iso_date_optional(data_raw["data_nascimento"], "data_nascimento")
    if "gestor_id" in data_raw and data_raw["gestor_id"] is not None:
        if data_raw["gestor_id"] == colaborador_id:
            raise BusinessRuleError("Um colaborador não pode ser gestor de si mesmo.")
        if not repo.buscar_colaborador_detalhe(data_raw["gestor_id"]):
            raise ResourceNotFoundError(f"Gestor ID {data_raw['gestor_id']} não encontrado.")
        payload["gestor_id"] = data_raw["gestor_id"]
    elif "gestor_id" in data_raw:
        payload["gestor_id"] = None

    for key in (
        "nome", "pis", "cargo", "departamento", "escala_tipo", "jornada_diaria_minutos",
        "horario_entrada", "horario_saida_intervalo", "horario_retorno_intervalo",
        "horario_saida", "tolerancia_diaria_minutos", "regra_escala_dominical",
        "telefone", "salario_base",
    ):
        if key in data_raw:
            val = data_raw[key]
            payload[key] = val.strip() if isinstance(val, str) else val

    if "genero" in data_raw:
        payload["genero"] = data_raw["genero"].upper() if data_raw["genero"] else None
    if "banco_horas_ativo" in data_raw and data_raw["banco_horas_ativo"] is not None:
        payload["banco_horas_ativo"] = 1 if data_raw["banco_horas_ativo"] else 0
    if "isento_ponto" in data_raw and data_raw["isento_ponto"] is not None:
        payload["isento_ponto"] = 1 if data_raw["isento_ponto"] else 0

    updated = repo.atualizar_colaborador(colaborador_id, payload)
    repo.registrar_auditoria_lgpd(
        usuario_id=user["id"],
        acao="COLABORADOR_ATUALIZADO",
        tipo_recurso="colaboradores",
        recurso_id=str(colaborador_id),
        detalhes=json.dumps({"campos": sorted(payload.keys())}),
        ip_origem=client_ip,
    )
    return _sanitize_colaborador_output(updated or atual, "admin")


def alterar_status_colaborador_dominio(
    colaborador_id: int,
    req: ColaboradorStatusRequest,
    user: dict,
    repo: ColaboradoresRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    _require_admin(user)
    atual = repo.buscar_colaborador_detalhe(colaborador_id)
    if not atual:
        raise ResourceNotFoundError(f"Colaborador ID {colaborador_id} não encontrado.")

    novo_status = (req.status or "").strip().upper()
    if novo_status not in VALID_CONTRATUAL_STATUSES:
        raise BusinessRuleError(
            f"Status inválido '{req.status}'. Permitidos: {sorted(VALID_CONTRATUAL_STATUSES)}."
        )

    data_desligamento = None
    if novo_status == "DESLIGADO":
        data_desligamento = (
            _validate_iso_date_optional(req.data_desligamento, "data_desligamento")
            or date.today().isoformat()
        )

    repo.alterar_status_colaborador(colaborador_id, novo_status, data_desligamento=data_desligamento)

    revogacao = {}
    if novo_status == "DESLIGADO":
        revogacao = repo.revogar_acessos_colaborador(colaborador_id)

    repo.registrar_auditoria_lgpd(
        usuario_id=user["id"],
        acao="COLABORADOR_DESLIGADO" if novo_status == "DESLIGADO" else "COLABORADOR_STATUS_ALTERADO",
        tipo_recurso="colaboradores",
        recurso_id=str(colaborador_id),
        detalhes=json.dumps({
            "status_anterior": atual.get("status_contratual") or "ATIVO",
            "novo_status": novo_status,
            "data_desligamento": data_desligamento,
            "motivo": req.motivo,
            "revogacao": revogacao,
        }),
        ip_origem=client_ip,
    )

    updated = repo.buscar_colaborador_detalhe(colaborador_id)
    res = _sanitize_colaborador_output(updated or atual, "admin")
    if revogacao:
        res["revogacao_acessos"] = revogacao
    return res
