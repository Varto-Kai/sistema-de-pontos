"""Domínio de Admissão Digital Tokenizada & Onboarding Pré-Contratual (Sprint 3 — TASK-090)."""
import hashlib
import json
import re
import secrets
from datetime import date, datetime, timedelta
from typing import List, Optional

from pydantic import BaseModel, Field

from ..core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    RateLimitExceededError,
    ResourceNotFoundError,
)
from ..core.ports import AdmissoesRepositoryPort, EmailSenderPort, IdentidadeRepositoryPort
from ..core.storage import save_file
from ..security import RateLimiter, SecurityEngine
from .colaboradores import VALID_CONTRACT_TYPES, validar_e_normalizar_cpf
from .identidade import CriarConviteRequest, VALID_ROLES, obter_url_base_frontend, solicitar_criacao_convite

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(month=2, day=28, year=d.year + years)


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()


class CriarAdmissaoRequest(BaseModel):
    nome_candidato: str = Field(..., min_length=2, max_length=150)
    email_candidato: str = Field(..., min_length=5, max_length=150)
    cargo: str = Field(..., min_length=2, max_length=100)
    departamento: str = Field("Operações", min_length=2, max_length=100)
    gestor_id: Optional[int] = None
    salario_proposto: Optional[float] = Field(None, ge=0)
    tipo_contrato: str = Field("CLT", max_length=30)
    escala_tipo: str = Field("5x2", max_length=30)
    data_inicio_prevista: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    dias_validade: int = Field(7, ge=1, le=30)


class EfetivarAdmissaoRequest(BaseModel):
    matricula: Optional[str] = Field(None, max_length=40)
    enviar_convite: bool = True
    role_convite: str = Field("colaborador", max_length=30)


def _sanitizar_processo_rh(proc: dict) -> dict:
    d = dict(proc)
    d.pop("token_hash", None)
    try:
        dados = json.loads(d.get("dados_preenchidos_json") or "{}")
    except Exception:
        dados = {}
    if dados.get("cpf"):
        dados["cpf_mascarado"] = SecurityEngine.mask_cpf(dados["cpf"])
        dados.pop("cpf", None)
    d["dados_preenchidos"] = dados

    try:
        docs = json.loads(d.get("documentos_enviados_json") or "[]")
    except Exception:
        docs = []
    d["documentos_enviados"] = docs
    return d


def criar_admissao_dominio(
    req: CriarAdmissaoRequest,
    user: dict,
    repo: AdmissoesRepositoryPort,
    email_sender: Optional[EmailSenderPort] = None,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") != "admin":
        raise ForbiddenError("Convites de admissão digital são restritos ao Administrador / RH.")

    email_norm = req.email_candidato.strip().lower()
    if not _EMAIL_RE.match(email_norm):
        raise BusinessRuleError("E-mail do candidato inválido.")

    tipo_contrato = (req.tipo_contrato or "CLT").strip().upper()
    if tipo_contrato not in VALID_CONTRACT_TYPES:
        raise BusinessRuleError(f"Tipo de contrato inválido. Permitidos: {sorted(VALID_CONTRACT_TYPES)}.")

    if req.gestor_id is not None and not repo.buscar_colaborador_por_id(req.gestor_id):
        raise ResourceNotFoundError(f"Gestor ID {req.gestor_id} não encontrado.")

    empresa = repo.obter_empresa_padrao()
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    now = datetime.now()
    expira_em = (now + timedelta(days=int(req.dias_validade))).strftime("%Y-%m-%d %H:%M:%S")
    criado_em = now.strftime("%Y-%m-%d %H:%M:%S")

    criado = repo.criar_processo_admissao({
        "empresa_id": int(empresa.get("id", 1)),
        "token_hash": token_hash,
        "nome_candidato": req.nome_candidato.strip(),
        "email_candidato": email_norm,
        "cargo": req.cargo.strip(),
        "departamento": req.departamento.strip(),
        "gestor_id": req.gestor_id,
        "salario_proposto": req.salario_proposto,
        "tipo_contrato": tipo_contrato,
        "escala_tipo": req.escala_tipo.strip(),
        "data_inicio_prevista": req.data_inicio_prevista,
        "criado_por_usuario_id": user.get("id"),
        "expira_em": expira_em,
        "criado_em": criado_em,
    })

    link = f"{obter_url_base_frontend()}/admissao/{raw_token}"
    if email_sender is not None:
        try:
            email_sender.enviar_email_convite(
                destinatario=email_norm,
                nome=req.nome_candidato.strip(),
                link_onboarding=link,
                expira_em_horas=int(req.dias_validade) * 24,
            )
        except Exception:
            pass

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="ADMISSAO_PROCESSO_CRIADO",
        tipo_recurso="processos_admissao",
        recurso_id=str(criado.get("id")),
        detalhes=json.dumps({"cargo": req.cargo.strip(), "departamento": req.departamento.strip()}),
        ip_origem=client_ip,
    )

    out = _sanitizar_processo_rh(criado)
    out["token"] = raw_token
    out["link_candidato"] = link
    return out


def listar_admissoes_dominio(
    user: dict,
    repo: AdmissoesRepositoryPort,
    status: Optional[str] = None,
) -> List[dict]:
    if user.get("role") != "admin":
        raise ForbiddenError("Listagem de processos de admissão restrita ao Administrador / RH.")
    rows = repo.listar_processos_admissao(status=status)
    return [_sanitizar_processo_rh(r) for r in rows]


def _buscar_processo_publico_valido(
    raw_token: str,
    repo: AdmissoesRepositoryPort,
    client_ip: str,
) -> dict:
    ident = f"admissao_pub:{client_ip}"
    permitido, restantes = RateLimiter.check_rate_limit(ident)
    if not permitido:
        raise RateLimitExceededError(
            f"Muitas tentativas de acesso. Tente novamente em {restantes} segundos.",
            retry_after=restantes,
        )

    if not raw_token or len(raw_token.strip()) < 16:
        RateLimiter.record_failure(ident)
        raise BusinessRuleError("Token de admissão inválido.")

    proc = repo.buscar_processo_por_token_hash(_hash_token(raw_token))
    if not proc:
        RateLimiter.record_failure(ident)
        raise ResourceNotFoundError("Convite de admissão não encontrado ou inválido.")

    RateLimiter.reset(ident)
    if proc["status"] != "AGUARDANDO_CANDIDATO":
        raise ConflictError("Este link de admissão já foi utilizado e não pode ser preenchido novamente.")

    exp_dt = datetime.strptime(str(proc["expira_em"])[:19], "%Y-%m-%d %H:%M:%S")
    if datetime.now() > exp_dt:
        raise BusinessRuleError("O prazo deste link de admissão expirou. Solicite novo envio ao RH.")
    return proc


def consultar_admissao_publica_dominio(
    raw_token: str,
    repo: AdmissoesRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    proc = _buscar_processo_publico_valido(raw_token, repo, client_ip)
    return {
        "nome_candidato": proc["nome_candidato"],
        "email_candidato": proc["email_candidato"],
        "cargo": proc["cargo"],
        "departamento": proc["departamento"],
        "tipo_contrato": proc["tipo_contrato"],
        "escala_tipo": proc["escala_tipo"],
        "data_inicio_prevista": proc["data_inicio_prevista"],
        "expira_em": proc["expira_em"],
        "status": proc["status"],
    }


def submeter_admissao_publica_dominio(
    raw_token: str,
    cpf: str,
    data_nascimento: Optional[str],
    telefone: Optional[str],
    pis: Optional[str],
    endereco: Optional[str],
    dados_bancarios: Optional[str],
    arquivos: List[dict],
    repo: AdmissoesRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    proc = _buscar_processo_publico_valido(raw_token, repo, client_ip)
    cpf_limpo = validar_e_normalizar_cpf(cpf)

    if repo.buscar_colaborador_por_cpf(cpf_limpo):
        raise ConflictError("Já existe colaborador ativo cadastrado com este CPF.")

    nasc_clean = None
    if data_nascimento and str(data_nascimento).strip():
        nasc_clean = str(data_nascimento).strip()[:10]
        try:
            datetime.strptime(nasc_clean, "%Y-%m-%d")
        except ValueError:
            raise BusinessRuleError("Data de nascimento deve estar no formato YYYY-MM-DD.")

    docs_salvos: List[dict] = []
    for item in arquivos:
        stored = save_file(
            content=item["content"],
            original_filename=item.get("filename") or "documento.pdf",
            content_type=item.get("content_type"),
            subdir=f"admissoes/{proc['id']}",
        )
        docs_salvos.append({
            "titulo": item.get("titulo") or stored.arquivo_nome,
            "categoria": "ADMISSAO",
            "arquivo_caminho": stored.arquivo_caminho,
            "arquivo_nome": stored.arquivo_nome,
            "arquivo_mime": stored.arquivo_mime,
            "arquivo_bytes": stored.arquivo_bytes,
            "hash_sha256": stored.hash_sha256,
        })

    dados_payload = {
        "cpf": cpf_limpo,
        "data_nascimento": nasc_clean,
        "telefone": (telefone or "").strip() or None,
        "pis": (pis or "").strip() or None,
        "endereco": (endereco or "").strip() or None,
        "dados_bancarios": (dados_bancarios or "").strip() or None,
    }
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    repo.submeter_dados_candidato(
        processo_id=int(proc["id"]),
        dados_json=json.dumps(dados_payload, ensure_ascii=False),
        docs_json=json.dumps(docs_salvos, ensure_ascii=False),
        submetido_em=now_iso,
    )
    repo.registrar_auditoria_lgpd(
        usuario_id=None,
        acao="ADMISSAO_CANDIDATO_SUBMETIDA",
        tipo_recurso="processos_admissao",
        recurso_id=str(proc["id"]),
        detalhes=json.dumps({"documentos_anexados": len(docs_salvos)}),
        ip_origem=client_ip,
    )
    return {
        "sucesso": True,
        "mensagem": "Dados e documentos recebidos com sucesso! O RH fará a conferência para efetivação.",
        "documentos_recebidos": len(docs_salvos),
    }


def efetivar_admissao_dominio(
    processo_id: int,
    req: EfetivarAdmissaoRequest,
    user: dict,
    repo: AdmissoesRepositoryPort,
    identidade_repo: Optional[IdentidadeRepositoryPort] = None,
    email_sender: Optional[EmailSenderPort] = None,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") != "admin":
        raise ForbiddenError("Efetivação de admissão restrita ao Administrador / RH.")

    proc = repo.buscar_processo_por_id(processo_id)
    if not proc:
        raise ResourceNotFoundError(f"Processo de admissão #{processo_id} não encontrado.")
    if proc["status"] == "EFETIVADO":
        raise ConflictError("Este processo de admissão já foi efetivado.")
    if proc["status"] != "SUBMETIDO":
        raise BusinessRuleError("O candidato ainda não preencheu os dados e documentos pré-admissionais.")

    if req.role_convite not in VALID_ROLES:
        raise BusinessRuleError(f"Role de convite inválida. Permitidas: {VALID_ROLES}.")

    dados = json.loads(proc.get("dados_preenchidos_json") or "{}")
    docs = json.loads(proc.get("documentos_enviados_json") or "[]")
    cpf_limpo = dados.get("cpf")
    if not cpf_limpo:
        raise BusinessRuleError("CPF do candidato não encontrado nos dados submetidos.")
    if repo.buscar_colaborador_por_cpf(cpf_limpo):
        raise ConflictError("Já existe um colaborador cadastrado com este CPF.")

    matricula = (req.matricula or "").strip() or f"MAT-{cpf_limpo[-6:]}"
    if repo.buscar_colaborador_por_matricula(matricula):
        matricula = f"{matricula}-{cpf_limpo[:4]}"

    data_adm = date.fromisoformat(str(proc["data_inicio_prevista"])[:10])
    fim_pa = _add_years(data_adm, 1) - timedelta(days=1)
    lim_pa = _add_years(data_adm, 2) - timedelta(days=1)

    colab_dados = {
        "empresa_id": int(proc.get("empresa_id") or 1),
        "gestor_id": proc.get("gestor_id"),
        "nome": proc["nome_candidato"],
        "cpf": cpf_limpo,
        "pis": dados.get("pis"),
        "matricula": matricula,
        "email": proc["email_candidato"],
        "cargo": proc["cargo"],
        "departamento": proc["departamento"],
        "escala_tipo": proc.get("escala_tipo") or "5x2",
        "data_admissao": proc["data_inicio_prevista"],
        "data_nascimento": dados.get("data_nascimento"),
        "telefone": dados.get("telefone"),
        "salario_base": proc.get("salario_proposto"),
        "tipo_contrato": proc.get("tipo_contrato") or "CLT",
    }
    doc_records = [
        {
            **d,
            "criado_por_usuario_id": user.get("id"),
        }
        for d in docs
    ]
    periodo_pa_dados = {
        "inicio_periodo": data_adm.isoformat(),
        "fim_periodo": fim_pa.isoformat(),
        "dias_direito": 30,
        "data_limite_concessao": lim_pa.isoformat(),
        "status": "DISPONIVEL" if fim_pa < date.today() else "EM_AQUISICAO",
    }

    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    res_acid = repo.efetivar_admissao_acid(
        processo_id=processo_id,
        colab_dados=colab_dados,
        doc_records=doc_records,
        periodo_aquisitivo_dados=periodo_pa_dados,
        efetivado_em=now_iso,
    )
    new_colab_id = int(res_acid["colaborador_id"])

    convite_res = None
    if req.enviar_convite and identidade_repo is not None and email_sender is not None:
        convite_res = solicitar_criacao_convite(
            req=CriarConviteRequest(
                email=proc["email_candidato"],
                role=req.role_convite,
                colaborador_id=new_colab_id,
            ),
            admin_user=user,
            repo=identidade_repo,
            email_sender=email_sender,
            client_ip=client_ip,
        )

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="ADMISSAO_EFETIVADA_ACID",
        tipo_recurso="processos_admissao",
        recurso_id=str(processo_id),
        detalhes=json.dumps({
            "colaborador_id": new_colab_id,
            "matricula": matricula,
            "documentos_transferidos": len(doc_records),
        }),
        ip_origem=client_ip,
    )

    return {
        "sucesso": True,
        "mensagem": f"Colaborador {proc['nome_candidato']} efetivado (ID {new_colab_id}) com prontuário e período aquisitivo provisionados.",
        "colaborador_id": new_colab_id,
        "matricula": matricula,
        "documentos_transferidos": len(doc_records),
        "convite": convite_res,
    }
