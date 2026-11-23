"""
Suíte de Testes Unitários — TASK-039 & TASK-040 (ADR-003: Clean Architecture & DIP).

Valida:
1. Regra da Dependência (via AST): Camadas internas (`backend/domains/`, `backend/core/`,
   `backend/calculation_engine.py`, `backend/portaria671.py`, `backend/security.py`) não
   importam nada de `fastapi`, `starlette`, `sqlalchemy`, `psycopg2`, `backend.database`
   ou `backend.repositories`.
2. Testabilidade Pura em Memória via Inversão de Dependência (`typing.Protocol`):
   Casos de uso (`RegistrarPontoUseCase`, `DecidirAjusteUseCase`, `ExportarFolhaUseCase`,
   `Portaria671AFD.verificar_integridade_cadeia`) executados 100% em memória com Fake
   Repositories, sem instanciar banco de dados ou servidor web.
"""
import ast
from pathlib import Path
from typing import Optional, List
import pytest

from backend.core.exceptions import (
    BusinessRuleError,
    ForbiddenError,
    UnauthorizedError,
    UnprocessableDomainError,
)
from backend.core.ports import (
    RepPRepositoryPort,
    PtrpRepositoryPort,
    FiscalRepositoryPort,
    CltRepositoryPort,
)
from backend.domains.rep_p import RegistroPontoRequest, RegistrarPontoUseCase
from backend.domains.ptrp import DecidirAjusteUseCase
from backend.domains.fiscal import ExportarFolhaUseCase
from backend.portaria671 import Portaria671AFD
from backend.security import SecurityEngine


# =========================================================
# 1. Validação Estática da Regra da Dependência (AST)
# =========================================================
FORBIDDEN_EXTERNAL_MODULES = {
    "fastapi",
    "starlette",
    "sqlalchemy",
    "psycopg2",
    "sqlite3",
    "uvicorn",
    "database",
    "repositories",
}


def _collect_imports(filepath: Path) -> List[str]:
    source = filepath.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(filepath))
    imported_modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported_modules.append(node.module)
    return imported_modules


def test_clean_architecture_dependency_rule_ast():
    """
    Garante estaticamente via AST que nenhum arquivo das camadas Entities e Use Cases
    conhece frameworks web (FastAPI/Starlette), ORMs (SQLAlchemy), drivers (psycopg2/sqlite3)
    ou implementações concretas de banco (`backend.database` / `backend.repositories`).
    """
    root = Path(__file__).resolve().parent.parent / "backend"
    inner_layer_files = [
        root / "calculation_engine.py",
        root / "portaria671.py",
        root / "security.py",
        root / "core" / "exceptions.py",
        root / "core" / "ports.py",
        root / "core" / "storage.py",
        root / "domains" / "identidade.py",
        root / "domains" / "colaboradores.py",
        root / "domains" / "atestados.py",
        root / "domains" / "pendencias.py",
        root / "domains" / "assinaturas.py",
        root / "domains" / "ferias.py",
        root / "domains" / "documentos.py",
        root / "domains" / "admissoes.py",
        root / "domains" / "rep_p.py",
        root / "domains" / "clt.py",
        root / "domains" / "ptrp.py",
        root / "domains" / "fiscal.py",
    ]

    for filepath in inner_layer_files:
        assert filepath.exists(), f"Arquivo da camada interna ausente: {filepath}"
        imports = _collect_imports(filepath)
        for imp in imports:
            parts = set(imp.split("."))
            violating = parts.intersection(FORBIDDEN_EXTERNAL_MODULES)
            assert not violating, (
                f"Violação da Regra da Dependência em {filepath.name}: "
                f"import proibido '{imp}' detectado na camada interna!"
            )


# =========================================================
# 2. Fake Repositories em Memória (Sem SQL / Sem FastAPI)
# =========================================================
class InMemoryRepPRepository:
    """Fake Repository em memória aderente ao protocolo `RepPRepositoryPort`."""

    def __init__(self, colab: dict, empresa: dict):
        self.colab = colab
        self.empresa = empresa
        self.marcacoes: List[dict] = []
        self.ajustes: List[dict] = []
        self.credenciais_offline: dict = {}

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        return self.colab if self.colab["id"] == colaborador_id else None

    def buscar_empresa_por_id(self, empresa_id: int) -> dict:
        return self.empresa

    def buscar_marcacao_por_idempotency_key(
        self, colaborador_id: int, idempotency_key: str
    ) -> Optional[dict]:
        for m in self.marcacoes:
            if m["colaborador_id"] == colaborador_id and m.get("idempotency_key") == idempotency_key:
                return {
                    **m,
                    "colaborador_nome": self.colab["nome"],
                    "colaborador_cpf": self.colab["cpf"]
                }
        return None

    def verificar_dispositivo_conhecido(self, colaborador_id: int, device_id: str) -> bool:
        return any(
            m["colaborador_id"] == colaborador_id and m.get("device_id") == device_id
            for m in self.marcacoes
        )

    def buscar_ultima_marcacao_colaborador(self, colaborador_id: int) -> Optional[dict]:
        do_colab = [m for m in self.marcacoes if m["colaborador_id"] == colaborador_id]
        return do_colab[-1] if do_colab else None

    def executar_com_trava_nsr(self, operacao):
        return operacao(self)

    def obter_ultimo_registro_cadeia(self) -> Optional[dict]:
        return self.marcacoes[-1] if self.marcacoes else None

    def inserir_marcacao(
        self, registro: dict, justificativa_voluntaria: Optional[str] = None
    ) -> None:
        self.marcacoes.append(dict(registro))
        if justificativa_voluntaria:
            self.ajustes.append({"nsr": registro["nsr"], "justificativa": justificativa_voluntaria})

    def inserir_marcacao_oficial(
        self, registro: dict, justificativa_voluntaria: Optional[str] = None
    ) -> int:
        self.inserir_marcacao(registro, justificativa_voluntaria=justificativa_voluntaria)
        return len(self.marcacoes)

    def projetar_marcacao_isolada(
        self,
        registro: dict,
        justificativa_voluntaria: Optional[str] = None,
        event_id: Optional[int] = None,
    ) -> bool:
        return True

    def sincronizar_projecoes_pendentes(self) -> int:
        return 0

    def fechar(self) -> None:
        pass

    def listar_marcacoes(self, colaborador_id: Optional[int], limite: int) -> List[dict]:
        return self.marcacoes[:limite]

    def buscar_marcacao_por_id(self, marcacao_id: int) -> Optional[dict]:
        for m in self.marcacoes:
            if m.get("id") == marcacao_id:
                return dict(m)
        return None

    def listar_marcacoes_dia(self, colaborador_id: int, data_iso: str) -> List[dict]:
        return [
            m for m in self.marcacoes
            if m["colaborador_id"] == colaborador_id and m["data_hora_marcacao"].startswith(data_iso)
        ]

    def verificar_folga_compensatoria(self, colaborador_id: int, data_iso: str) -> bool:
        return False

    def registrar_invalidacao_folga(self, colaborador_id: int, data_iso: str, novo_nsr: int) -> None:
        pass

    def inserir_credencial_offline(self, credencial: dict) -> None:
        self.credenciais_offline[credencial["id"]] = dict(credencial)

    def buscar_credencial_offline(self, credencial_id: str) -> Optional[dict]:
        return self.credenciais_offline.get(credencial_id)

    def revogar_credenciais_offline(self, colaborador_id: int, device_id: Optional[str] = None) -> int:
        count = 0
        for c in self.credenciais_offline.values():
            if c["colaborador_id"] == colaborador_id and (device_id is None or c["device_id"] == device_id):
                if c.get("revogada", 0) == 0:
                    c["revogada"] = 1
                    count += 1
        return count


class InMemoryPtrpRepository:
    """Fake Repository em memória aderente ao protocolo `PtrpRepositoryPort`."""

    def __init__(self, ajuste: dict, status_competencia: str = "ABERTO"):
        self.ajustes = {ajuste["id"]: dict(ajuste)}
        self.status_competencia = status_competencia

    def obter_competencia(self, mes_ano: str) -> Optional[dict]:
        return {"mes_ano": mes_ano, "status": self.status_competencia, "versao_atual": 1}

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        return {"id": colaborador_id, "gestor_id": 20, "nome": "Colaborador Fake"}

    def buscar_ajuste_por_id(self, ajuste_id: int) -> Optional[dict]:
        return self.ajustes.get(ajuste_id)

    def atualizar_decisao_ajuste(
        self,
        ajuste_id: int,
        status: str,
        aprovado_por: str,
        aprovador_usuario_id: int,
        justificativa_decisao: str,
        data_aprovacao: str,
        desconsiderar_marcacao_id: Optional[int] = None,
        motivo_desconsideracao: Optional[str] = None
    ) -> None:
        self.ajustes[ajuste_id].update({
            "status": status,
            "aprovado_por": aprovado_por,
            "aprovador_usuario_id": aprovador_usuario_id,
            "justificativa_decisao": justificativa_decisao,
            "data_aprovacao": data_aprovacao
        })

    # Métodos restantes do protocolo para conformidade estrutural
    def inserir_ajuste(self, dados_ajuste: dict, desconsiderar_marcacao_id: Optional[int] = None) -> int:
        return 1

    def listar_ajustes(self, colaborador_id: Optional[int] = None) -> List[dict]:
        return list(self.ajustes.values())

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        return []

    def listar_ajustes_pendentes_equipe(self, liderados_ids: List[int]) -> List[dict]:
        return []

    def contar_marcacoes_dia(self, colaborador_id: int, data_iso: str) -> int:
        return 0

    def listar_todos_colaboradores(self) -> List[dict]:
        return []

    def salvar_fechamento_competencia(self, *args, **kwargs) -> None:
        pass

    def salvar_reabertura_competencia(self, *args, **kwargs) -> None:
        pass

    def listar_historico_espelhos_competencia(self, mes_ano: str) -> List[dict]:
        return []

    def buscar_ultimo_espelho_colaborador(self, colaborador_id: int, mes_ano: str) -> Optional[dict]:
        return None

    def salvar_assinatura_espelho(self, *args, **kwargs) -> None:
        pass

    def registrar_auditoria_lgpd(self, *args, **kwargs) -> None:
        pass


class InMemoryCltRepository:
    """Fake Repository em memória aderente ao protocolo `CltRepositoryPort`."""

    def __init__(self, colab: dict, marcacoes: List[dict]):
        self.colab = colab
        self.marcacoes = marcacoes

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        return self.colab if self.colab["id"] == colaborador_id else None

    def listar_marcacoes_periodo(self, colaborador_id: int, mes_ano: str) -> List[dict]:
        return self.marcacoes

    def listar_ajustes_periodo(self, colaborador_id: int, mes_ano: str) -> List[dict]:
        return []

    def buscar_espelho_mensal(self, colaborador_id: int, mes_ano: str) -> Optional[dict]:
        return None

    def listar_datas_afastamento_periodo(self, colaborador_id: int, mes_ano: str) -> dict:
        return {}


class InMemoryFiscalRepository:
    """Fake Repository em memória aderente ao protocolo `FiscalRepositoryPort`."""

    def __init__(self, colab: dict, status_competencia: str, rubricas: dict):
        self.colab = colab
        self.status_competencia = status_competencia
        self.rubricas = rubricas
        self.auditorias: List[dict] = []

    def obter_competencia(self, mes_ano: str) -> Optional[dict]:
        return {"mes_ano": mes_ano, "status": self.status_competencia, "versao_atual": 1}

    def buscar_empresa_por_id(self, empresa_id: int) -> dict:
        return {"id": 1, "razao_social": "TECH CORP LTDA", "cnpj": "12345678000199"}

    def listar_rubricas_empresa(self, empresa_id: int) -> dict:
        return self.rubricas

    def listar_colaboradores_fiscal(self, role: str, usuario_colaborador_id: Optional[int], filtro_colaborador_id: Optional[int] = None, empresa_id: Optional[int] = None) -> List[dict]:
        return [self.colab]

    def registrar_auditoria_lgpd(self, **kwargs) -> None:
        self.auditorias.append(kwargs)

    def listar_todas_marcacoes_ordenadas(self) -> List[dict]:
        return []

    def obter_empresa_padrao(self) -> dict:
        return self.buscar_empresa_por_id(1)

    def listar_marcacoes_intervalo(self, data_inicio: Optional[str], data_fim: Optional[str], colaborador_id: Optional[int] = None) -> List[dict]:
        return []

    def listar_ajustes_intervalo(self, colaborador_id: int, data_inicio: str, data_fim: str, apenas_inclusao: Optional[bool] = None) -> List[dict]:
        return []


# =========================================================
# 3. Testes Unitários de Casos de Uso Puros (Zero DB / Web)
# =========================================================
def test_dip_registrar_ponto_use_case_in_memory():
    """
    Testa `RegistrarPontoUseCase` puramente em memória:
    - Conformidade estrutural com `RepPRepositoryPort`
    - Geração de NSR sequencial e cadeia criptográfica SHA-256
    - Idempotência (`idempotency_key`)
    - Minimização LGPD para cargo de confiança Art. 62 (`isento_ponto=1`)
    - Alertas passivos (`LOCALIZACAO_SUSPEITA`, `DISPOSITIVO_NOVO`) sem bloqueio
    """
    senha_hash = SecurityEngine.hash_password("minha_senha_123")
    colab = {
        "id": 10,
        "empresa_id": 1,
        "nome": "Dra. Clarice Lispector",
        "cpf": "123.456.789-01",
        "isento_ponto": 1  # Art. 62 CLT: deve suprimir coordenadas GPS!
    }
    empresa = {
        "id": 1,
        "lat_sede": -23.5614,
        "lng_sede": -46.6558,
        "raio_tolerancia_metros": 150.0
    }
    fake_repo = InMemoryRepPRepository(colab=colab, empresa=empresa)
    assert isinstance(fake_repo, RepPRepositoryPort)

    use_case = RegistrarPontoUseCase(repo=fake_repo)
    user = {"id": 99, "colaborador_id": 10, "role": "colaborador", "senha_hash": senha_hash}

    req = RegistroPontoRequest(
        senha="minha_senha_123",
        latitude=-23.5614,
        longitude=-46.6558,
        idempotency_key="uuid-in-memory-001",
        mock_location_detected=True,
        device_id="iphone-16-pro"
    )

    res1 = use_case.execute(req=req, user=user)
    assert res1["sucesso"] is True
    assert res1["comprovante"]["nsr"] == 1
    assert res1["comprovante"]["hash_anterior"] == Portaria671AFD.GENESIS_HASH
    # Art. 62 CLT: geolocalização suprimida em memória
    assert res1["comprovante"]["geolocalizacao"]["latitude"] is None
    assert res1["comprovante"]["geolocalizacao"]["longitude"] is None
    assert "LOCALIZACAO_SUSPEITA" in res1["alerta_auditoria"]
    assert "DISPOSITIVO_NOVO" in res1["alerta_auditoria"]

    # Chamada repetida com mesma idempotency_key não duplica NSR na lista em memória
    res2 = use_case.execute(req=req, user=user)
    assert res2["comprovante"]["nsr"] == 1
    assert len(fake_repo.marcacoes) == 1

    # Validação da cadeia SHA-256 puramente em memória via Portaria671AFD
    integridade = Portaria671AFD.verificar_integridade_cadeia(fake_repo.marcacoes)
    assert integridade["status"] == "INTEGRO"
    assert integridade["total_marcacoes"] == 1


def test_dip_decidir_ajuste_use_case_governanca_ec002_in_memory():
    """
    Testa `DecidirAjusteUseCase` puramente em memória:
    - Bloqueio EC-002 (auto-aprovação de gestor) lançando `ForbiddenError`
    - Bloqueio de competência fechada lançando `BusinessRuleError`
    - Aprovação legítima por gestor de outro colaborador
    """
    ajuste_proprio = {
        "id": 50,
        "colaborador_id": 2,
        "data_ajuste": "2026-11-04",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": "Esqueci de bater entrada",
        "status": "PENDENTE"
    }
    fake_repo = InMemoryPtrpRepository(ajuste=ajuste_proprio, status_competencia="ABERTO")
    assert isinstance(fake_repo, PtrpRepositoryPort)

    use_case = DecidirAjusteUseCase(repo=fake_repo)
    gestor_user = {"id": 20, "colaborador_id": 2, "role": "gestor", "email": "gestor@kairos.com"}

    # 1. Gestor tentando aprovar o próprio ajuste -> ForbiddenError (EC-002)
    with pytest.raises(ForbiddenError) as exc_info:
        use_case.execute(ajuste_id=50, acao="APROVADO", justificativa_decisao="Ok", user=gestor_user)
    assert "EC-002" in exc_info.value.detail

    # 2. Admin pode aprovar o ajuste do gestor em competência aberta
    admin_user = {"id": 1, "colaborador_id": 999, "role": "admin", "email": "admin@kairos.com"}
    res = use_case.execute(ajuste_id=50, acao="APROVADO", justificativa_decisao="Homologado pelo RH", user=admin_user)
    assert res["sucesso"] is True
    assert fake_repo.ajustes[50]["status"] == "APROVADO"

    # 3. Competência fechada bloqueia decisão com BusinessRuleError
    fake_repo.status_competencia = "FECHADO"
    with pytest.raises(BusinessRuleError) as exc_closed:
        use_case.execute(ajuste_id=50, acao="REJEITADO", justificativa_decisao="Tarde", user=admin_user)
    assert "Competência fechada" in exc_closed.value.detail


def test_dip_exportar_folha_use_case_in_memory():
    """
    Testa `ExportarFolhaUseCase` puramente em memória:
    - Competência aberta sem previa=True lança `BusinessRuleError`
    - Falta de rubrica lança `UnprocessableDomainError` (HTTP 422)
    - Competência fechada com rubricas configuradas exporta eventos oficialmente
    """
    colab = {
        "id": 1,
        "nome": "Victor Lacerda",
        "cpf": "111.222.333-44",
        "matricula": "MAT-001",
        "jornada_diaria_minutos": 480,
        "escala_tipo": "5x2",
        "horario_entrada": "08:00",
        "horario_saida_intervalo": "12:00",
        "horario_retorno_intervalo": "13:00",
        "horario_saida": "17:00",
        "banco_horas_ativo": 1
    }
    marcacoes = [
        {"data_hora_marcacao": "2026-10-01T08:00:00-03:00", "desconsiderada": 0},
        {"data_hora_marcacao": "2026-10-01T12:00:00-03:00", "desconsiderada": 0},
        {"data_hora_marcacao": "2026-10-01T13:00:00-03:00", "desconsiderada": 0},
        {"data_hora_marcacao": "2026-10-01T17:00:00-03:00", "desconsiderada": 0},
    ]
    clt_repo = InMemoryCltRepository(colab=colab, marcacoes=marcacoes)
    assert isinstance(clt_repo, CltRepositoryPort)

    # 1. Competência aberta sem previa -> BusinessRuleError
    fiscal_repo_aberto = InMemoryFiscalRepository(colab=colab, status_competencia="ABERTO", rubricas={})
    assert isinstance(fiscal_repo_aberto, FiscalRepositoryPort)
    use_case_aberto = ExportarFolhaUseCase(repo=fiscal_repo_aberto, clt_repo=clt_repo)
    admin_user = {"id": 1, "role": "admin", "colaborador_id": None}

    with pytest.raises(BusinessRuleError):
        use_case_aberto.execute(empresa_id=1, mes_ano="2026-10", previa=False, user=admin_user)

    # 2. Competência fechada sem rubricas cadastradas -> UnprocessableDomainError (422)
    fiscal_repo_sem_rubricas = InMemoryFiscalRepository(colab=colab, status_competencia="FECHADO", rubricas={})
    use_case_sem_rub = ExportarFolhaUseCase(repo=fiscal_repo_sem_rubricas, clt_repo=clt_repo)

    with pytest.raises(UnprocessableDomainError) as exc_422:
        use_case_sem_rub.execute(empresa_id=1, mes_ano="2026-10", previa=False, user=admin_user)
    assert exc_422.value.status_code == 422
    assert "HORAS_NORMAIS" in exc_422.value.detail
