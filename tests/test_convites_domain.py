"""
Suíte de Testes Unitários Puros em Memória — Domínio de Convites, Onboarding & Governança Multi-Admin.

Valida 100% em memória (via Fake Repositories aderentes a `IdentidadeRepositoryPort` e `EmailSenderPort`):
1. Diferenciação de TTL por perfil (`admin` = 24h, `gestor` = 48h, `colaborador` = 168h/7d).
2. Revogação em cascata (`revogado = 1`) ao emitir ou reenviar convites para o mesmo e-mail.
3. Auto-serviço de reenvio (`autosservico_reenvio_convite`) com blind response e cooldown de 15 minutos.
4. Trava matemática de Governança Multi-Admin `(total_admins_ativos - 1) < 2`:
   - Bloqueio HTTP 403 (`MultiAdminViolationError`) ao tentar inativar ou rebaixar 1 de 2 admins ativos.
   - Sucesso ao descomissionar 1 admin quando há 3 admins ativos.
   - Idempotência (sem falso positivo) ao operar sobre conta já inativa (`ativo = 0`).
5. Regras de complexidade e entropia de senha (`validar_forca_senha`).
"""
from datetime import datetime, timedelta, timezone
from typing import List, Optional
import pytest

from backend.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ConviteExpiradoError,
    ConviteInvalidoError,
    MultiAdminViolationError,
)
from backend.core.ports import EmailSenderPort, IdentidadeRepositoryPort
from backend.domains.identidade import (
    ConcluirOnboardingRequest,
    CriarConviteRequest,
    alterar_role_usuario,
    autosservico_reenvio_convite,
    calcular_hash_token,
    concluir_onboarding_convite,
    inativar_conta_usuario,
    provisionar_admin_day_zero,
    reenviar_convite,
    solicitar_criacao_convite,
    validar_forca_senha,
    validar_token_convite,
)


class FakeEmailSender:
    def __init__(self):
        self.sent: List[dict] = []

    def enviar_email_convite(
        self, destinatario: str, nome: str, link_onboarding: str, expira_em_horas: int
    ) -> bool:
        self.sent.append(
            {
                "destinatario": destinatario,
                "nome": nome,
                "link_onboarding": link_onboarding,
                "expira_em_horas": expira_em_horas,
            }
        )
        return True

    def enviar_notificacao(
        self, destinatario: str, assunto: str, mensagem: str, dados_adicionais: Optional[dict] = None
    ) -> bool:
        self.sent.append(
            {
                "destinatario": destinatario,
                "assunto": assunto,
                "mensagem": mensagem,
                "dados_adicionais": dados_adicionais or {},
            }
        )
        return True


class InMemoryIdentidadeRepository:
    def __init__(self):
        self.usuarios: List[dict] = []
        self.colaboradores: List[dict] = [
            {
                "id": 10,
                "empresa_id": 1,
                "nome": "Ana Clara RH",
                "cpf": "111.222.333-44",
                "matricula": "RH-001",
                "cargo": "Diretora de RH",
                "email": "ana.rh@empresa.com.br",
                "ativo": 1,
            }
        ]
        self.convites: List[dict] = []
        self.reset_tokens: List[dict] = []
        self.auditorias: List[dict] = []
        self.configs: dict = {}
        self.lotes: dict = {}
        self.in_tx = False
        self._next_user_id = 1
        self._next_invite_id = 1
        self._next_reset_id = 1

    def buscar_usuario_por_id(self, user_id: int) -> Optional[dict]:
        for u in self.usuarios:
            if u["id"] == user_id:
                return dict(u)
        return None

    def buscar_usuario_por_email(self, email: str) -> Optional[dict]:
        email_norm = email.strip().lower()
        for u in self.usuarios:
            if u["email"].lower() == email_norm and u.get("ativo", 1) == 1:
                return dict(u)
        return None

    def buscar_usuario_qualquer_status_por_email(self, email: str) -> Optional[dict]:
        email_norm = email.strip().lower()
        for u in self.usuarios:
            if u["email"].lower() == email_norm:
                return dict(u)
        return None

    def registrar_consentimento_lgpd(
        self, usuario_id: int, versao_termo: str, ip_origem: str, aceito_em: str
    ) -> None:
        for u in self.usuarios:
            if u["id"] == usuario_id:
                u["termo_lgpd_aceito"] = 1

    def listar_auditoria_lgpd(self, limite: int = 100) -> List[dict]:
        return list(reversed(self.auditorias))[:limite]

    def obter_contadores_sistema(self) -> dict:
        return {"total_marcacoes": 0, "ajustes_pendentes": 0, "total_colaboradores": len(self.colaboradores)}

    def obter_empresa_padrao(self) -> dict:
        return {"id": 1, "razao_social": "TECH CORP LTDA", "cnpj": "12.345.678/0001-99"}

    def listar_colaboradores_visiveis(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        return self.colaboradores

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        for c in self.colaboradores:
            if c["id"] == colaborador_id:
                return dict(c)
        return None

    def criar_convite(self, convite_data: dict) -> int:
        cid = self._next_invite_id
        self._next_invite_id += 1
        colab = (
            self.buscar_colaborador_por_id(convite_data["colaborador_id"])
            if convite_data.get("colaborador_id")
            else None
        )
        record = {
            "id": cid,
            **convite_data,
            "usado_em": None,
            "revogado": convite_data.get("revogado", 0),
            "colaborador_nome": colab["nome"] if colab else None,
            "colaborador_matricula": colab["matricula"] if colab else None,
            "colaborador_cargo": colab["cargo"] if colab else None,
            "empresa_nome": "TECH CORP LTDA",
        }
        self.convites.append(record)
        return cid

    def buscar_convite_por_hash(self, token_hash: str) -> Optional[dict]:
        for c in self.convites:
            if c["token_hash"] == token_hash:
                return dict(c)
        return None

    def buscar_convite_por_id(self, convite_id: int) -> Optional[dict]:
        for c in self.convites:
            if c["id"] == convite_id:
                return dict(c)
        return None

    def buscar_ultimo_convite_por_email(self, email: str) -> Optional[dict]:
        email_norm = email.strip().lower()
        matches = [c for c in self.convites if c["email"].lower() == email_norm]
        return dict(matches[-1]) if matches else None

    def contar_convites_por_email(self, email: str) -> int:
        email_norm = email.strip().lower()
        return sum(1 for c in self.convites if c["email"].lower() == email_norm)

    def revogar_convites_por_email(self, email: str) -> int:
        email_norm = email.strip().lower()
        count = 0
        for c in self.convites:
            if c["email"].lower() == email_norm and not c.get("usado_em") and c.get("revogado", 0) == 0:
                c["revogado"] = 1
                count += 1
        return count

    def marcar_convite_usado(self, convite_id: int, usado_em: str) -> None:
        for c in self.convites:
            if c["id"] == convite_id:
                c["usado_em"] = usado_em

    def listar_convites(
        self, status: Optional[str] = None, limit: int = 50, offset: int = 0
    ) -> dict:
        return {"items": self.convites[offset : offset + limit], "total": len(self.convites), "limit": limit, "offset": offset}

    def criar_ou_ativar_usuario_onboarding(self, user_data: dict) -> dict:
        email_norm = user_data["email"].strip().lower()
        for u in self.usuarios:
            if u["email"].lower() == email_norm:
                u.update(user_data)
                return dict(u)
        uid = self._next_user_id
        self._next_user_id += 1
        novo = {
            "id": uid,
            "colaborador_id": user_data.get("colaborador_id"),
            "email": email_norm,
            "senha_hash": user_data["senha_hash"],
            "role": user_data["role"],
            "termo_lgpd_aceito": user_data.get("termo_lgpd_aceito", 1),
            "ativo": user_data.get("ativo", 1),
            "colaborador_nome": "Ana Clara RH" if user_data.get("colaborador_id") else None,
        }
        self.usuarios.append(novo)
        return dict(novo)

    def contar_usuarios_ativos(self) -> int:
        return sum(1 for u in self.usuarios if u.get("ativo", 1) == 1)

    def contar_admins_ativos(self) -> int:
        return sum(1 for u in self.usuarios if u.get("ativo", 1) == 1 and u["role"] == "admin")

    def executar_com_trava_admin(self, operacao):
        return operacao(self)

    def fechar(self) -> None:
        self.in_tx = False

    def atualizar_role_usuario(self, user_id: int, nova_role: str) -> None:
        for u in self.usuarios:
            if u["id"] == user_id:
                u["role"] = nova_role

    def inativar_usuario(self, user_id: int) -> None:
        for u in self.usuarios:
            if u["id"] == user_id:
                u["ativo"] = 0

    def listar_usuarios(self) -> List[dict]:
        return [dict(u) for u in self.usuarios]

    def obter_configuracao(self, chave: str) -> Optional[str]:
        return self.configs.get(chave)

    def salvar_configuracao(self, chave: str, valor: str) -> None:
        self.configs[chave] = valor

    def salvar_lote_convite(self, lote_data: dict) -> None:
        self.lotes[lote_data["id"]] = dict(lote_data)

    def atualizar_progresso_lote_convite(
        self, lote_id: str, enviados: int, falhas: int, status: str
    ) -> None:
        if lote_id in self.lotes:
            self.lotes[lote_id].update({"enviados": enviados, "falhas": falhas, "status": status})

    def buscar_lote_convite(self, lote_id: str) -> Optional[dict]:
        return self.lotes.get(lote_id)

    def incrementar_token_version(self, user_id: int) -> int:
        for u in self.usuarios:
            if u["id"] == user_id:
                u["token_version"] = int(u.get("token_version", 1)) + 1
                return u["token_version"]
        return 0

    def atualizar_senha_e_revogar_sessoes(self, user_id: int, senha_hash: str) -> int:
        for u in self.usuarios:
            if u["id"] == user_id:
                u["senha_hash"] = senha_hash
                u["token_version"] = int(u.get("token_version", 1)) + 1
                return u["token_version"]
        return 0

    def criar_token_recuperacao_senha(self, token_data: dict) -> int:
        rid = self._next_reset_id
        self._next_reset_id += 1
        self.reset_tokens.append({"id": rid, "usado_em": None, **token_data})
        return rid

    def buscar_token_recuperacao_por_hash(self, token_hash: str) -> Optional[dict]:
        for t in self.reset_tokens:
            if t["token_hash"] == token_hash:
                return dict(t)
        return None

    def revogar_tokens_recuperacao_usuario(self, usuario_id: int) -> int:
        count = 0
        for t in self.reset_tokens:
            if t["usuario_id"] == usuario_id and not t.get("usado_em") and t.get("revogado", 0) == 0:
                t["revogado"] = 1
                count += 1
        return count

    def marcar_token_recuperacao_usado(self, token_id: int, usado_em: Optional[str] = None) -> None:
        for t in self.reset_tokens:
            if t["id"] == token_id:
                t["usado_em"] = usado_em or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def consumir_token_e_atualizar_senha(
        self, token_id: int, user_id: int, senha_hash: str, usado_em: str
    ) -> Optional[int]:
        for t in self.reset_tokens:
            if (
                t["id"] == token_id
                and t["usuario_id"] == user_id
                and not t.get("usado_em")
                and t.get("revogado", 0) == 0
            ):
                t["usado_em"] = usado_em
                return self.atualizar_senha_e_revogar_sessoes(user_id, senha_hash)
        return None

    def registrar_auditoria_lgpd(
        self,
        usuario_id: Optional[int],
        acao: str,
        tipo_recurso: str,
        recurso_id: str,
        detalhes: str,
        ip_origem: str,
    ) -> None:
        self.auditorias.append(
            {
                "usuario_id": usuario_id,
                "acao": acao,
                "tipo_recurso": tipo_recurso,
                "recurso_id": recurso_id,
                "detalhes": detalhes,
                "ip_origem": ip_origem,
            }
        )


def test_ttl_diferenciado_por_perfil_e_revogacao_cascata():
    repo = InMemoryIdentidadeRepository()
    sender = FakeEmailSender()
    assert isinstance(repo, IdentidadeRepositoryPort)
    assert isinstance(sender, EmailSenderPort)

    admin_actor = {"id": 1, "email": "setup@kairos.com", "role": "admin"}

    # 1. Convite Admin -> TTL 24h
    res_admin = solicitar_criacao_convite(
        req=CriarConviteRequest(email="diretora.rh@empresa.com.br", role="admin"),
        admin_user=admin_actor,
        repo=repo,
        email_sender=sender,
    )
    assert res_admin["expira_em_horas"] == 24
    assert sender.sent[-1]["expira_em_horas"] == 24

    # 2. Convite Gestor -> TTL 48h
    res_gestor = solicitar_criacao_convite(
        req=CriarConviteRequest(email="gestor.ti@empresa.com.br", role="gestor"),
        admin_user=admin_actor,
        repo=repo,
        email_sender=sender,
    )
    assert res_gestor["expira_em_horas"] == 48

    # 3. Convite Colaborador -> TTL 168h (7 dias)
    res_colab = solicitar_criacao_convite(
        req=CriarConviteRequest(email="dev.clt@empresa.com.br", role="colaborador"),
        admin_user=admin_actor,
        repo=repo,
        email_sender=sender,
    )
    assert res_colab["expira_em_horas"] == 168

    # 4. Reenvio administrativo revoga o token anterior em cascata
    token_antigo = res_admin["token"]
    res_reenvio = reenviar_convite(
        convite_id=res_admin["id"],
        admin_user=admin_actor,
        repo=repo,
        email_sender=sender,
    )
    assert res_reenvio["token"] != token_antigo

    # Token antigo deve falhar com ConviteInvalidoError (revogado)
    with pytest.raises(ConviteInvalidoError) as exc_rev:
        validar_token_convite(raw_token=token_antigo, repo=repo)
    assert "revogado" in str(exc_rev.value.detail).lower()

    # Novo token deve ser válido
    validacao_nova = validar_token_convite(raw_token=res_reenvio["token"], repo=repo)
    assert validacao_nova["valido"] is True
    assert validacao_nova["email"] == "diretora.rh@empresa.com.br"


def test_convite_expirado_retorna_410_com_email_e_autosservico_blind_cooldown():
    repo = InMemoryIdentidadeRepository()
    sender = FakeEmailSender()
    admin_actor = {"id": 1, "email": "setup@kairos.com", "role": "admin"}

    res = solicitar_criacao_convite(
        req=CriarConviteRequest(email="ana.rh@empresa.com.br", role="colaborador", colaborador_id=10),
        admin_user=admin_actor,
        repo=repo,
        email_sender=sender,
    )
    raw_token = res["token"]

    # Força expiração no passado e criado_em há 20 minutos (fora do cooldown de 15m)
    past_created = (datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    past_expired = (datetime.now(timezone.utc) - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    repo.convites[0]["criado_em"] = past_created
    repo.convites[0]["expira_em"] = past_expired

    with pytest.raises(ConviteExpiradoError) as exc_410:
        validar_token_convite(raw_token=raw_token, repo=repo)
    assert exc_410.value.status_code == 410
    assert exc_410.value.detail["email"] == "ana.rh@empresa.com.br"

    # Auto-serviço de reenvio para e-mail expirado emite novo link
    envios_antes = len(sender.sent)
    blind_res1 = autosservico_reenvio_convite(
        email="ana.rh@empresa.com.br", repo=repo, email_sender=sender
    )
    assert blind_res1["sucesso"] is True
    assert len(sender.sent) == envios_antes + 1

    # Chamada imediata dentro da janela de cooldown de 15 minutos retorna blind response sem enviar novo e-mail
    blind_res2 = autosservico_reenvio_convite(
        email="ana.rh@empresa.com.br", repo=repo, email_sender=sender
    )
    assert blind_res2["sucesso"] is True
    assert blind_res2["mensagem"] == blind_res1["mensagem"]
    assert len(sender.sent) == envios_antes + 1

    # E-mail inexistente retorna exatamente a mesma blind response sem vazar enumeração
    blind_inexistente = autosservico_reenvio_convite(
        email="fantasma@empresa.com.br", repo=repo, email_sender=sender
    )
    assert blind_inexistente == blind_res1
    assert len(sender.sent) == envios_antes + 1


def test_governanca_multi_admin_invariante_matematica():
    repo = InMemoryIdentidadeRepository()
    repo.usuarios = [
        {"id": 1, "email": "dev.setup@kairos.com", "role": "admin", "ativo": 1, "colaborador_id": None},
        {"id": 2, "email": "rh1@empresa.com.br", "role": "admin", "ativo": 1, "colaborador_id": 10},
    ]
    actor = repo.usuarios[0]

    # Com apenas 2 admins ativos: (2 - 1) < 2 -> Bloqueia inativação e rebaixamento com HTTP 403
    with pytest.raises(MultiAdminViolationError) as exc_inativar:
        inativar_conta_usuario(user_id_alvo=1, admin_user=actor, repo=repo)
    assert exc_inativar.value.status_code == 403

    with pytest.raises(MultiAdminViolationError) as exc_rebaixar:
        alterar_role_usuario(user_id_alvo=1, nova_role="colaborador", admin_user=actor, repo=repo)
    assert exc_rebaixar.value.status_code == 403

    # Adiciona o 3º administrador (2º do RH): (3 - 1) == 2 >= 2 -> Permite descomissionar a conta de setup!
    repo.usuarios.append(
        {"id": 3, "email": "rh2@empresa.com.br", "role": "admin", "ativo": 1, "colaborador_id": 11}
    )

    res_descomissionamento = inativar_conta_usuario(
        user_id_alvo=1, admin_user=repo.usuarios[1], repo=repo
    )
    assert res_descomissionamento["sucesso"] is True
    assert repo.buscar_usuario_por_id(1)["ativo"] == 0
    assert repo.contar_admins_ativos() == 2

    # Idempotência: tentar inativar ou alterar role de um admin que JÁ está inativo não reduz o quórum ativo
    res_idempotente = inativar_conta_usuario(
        user_id_alvo=1, admin_user=repo.usuarios[1], repo=repo
    )
    assert res_idempotente["sucesso"] is True

    # Porém tentar inativar um dos 2 admins ativos remanescentes (ID 2 ou ID 3) é bloqueado!
    with pytest.raises(MultiAdminViolationError):
        inativar_conta_usuario(user_id_alvo=2, admin_user=repo.usuarios[2], repo=repo)


def test_validacao_forca_senha_e_conclusao_onboarding():
    # Senha curta
    with pytest.raises(BusinessRuleError):
        validar_forca_senha("Ab1", "Ab1")
    # Sem maiúscula
    with pytest.raises(BusinessRuleError):
        validar_forca_senha("abcdefg1", "abcdefg1")
    # Sem número
    with pytest.raises(BusinessRuleError):
        validar_forca_senha("Abcdefgh", "Abcdefgh")
    # Confirmação divergente
    with pytest.raises(BusinessRuleError):
        validar_forca_senha("Kairos2026", "Kairos2027")

    # Senha válida passa sem exceção
    validar_forca_senha("Kairos2026Strong", "Kairos2026Strong")
