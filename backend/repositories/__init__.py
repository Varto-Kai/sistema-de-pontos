from .base import SqlRepositoryBase
from .sql_repositories import (
    SqlIdentidadeRepository,
    SqlRepPRepository,
    SqlCltRepository,
    SqlPtrpRepository,
    SqlFiscalRepository,
    SqlEscalasProjectionRepository,
)
from .sql_colaboradores import SqlColaboradoresRepository
from .sql_atestados import SqlAtestadosRepository
from .sql_pendencias import SqlPendenciasRepository
from .sql_assinaturas import SqlAssinaturasRepository
from .sql_ferias import SqlFeriasRepository
from .sql_documentos import SqlDocumentosRepository
from .sql_admissoes import SqlAdmissoesRepository
from .sql_event_store import SqlEventStoreRepository
from .unit_of_work import SqlUnitOfWork
from .shared_queries import (
    registrar_auditoria_lgpd_sql,
    buscar_colaborador_por_id_sql,
    listar_liderados_gestor_sql,
)

__all__ = [
    "SqlRepositoryBase",
    "SqlIdentidadeRepository",
    "SqlRepPRepository",
    "SqlCltRepository",
    "SqlPtrpRepository",
    "SqlFiscalRepository",
    "SqlEscalasProjectionRepository",
    "SqlColaboradoresRepository",
    "SqlAtestadosRepository",
    "SqlPendenciasRepository",
    "SqlAssinaturasRepository",
    "SqlFeriasRepository",
    "SqlDocumentosRepository",
    "SqlAdmissoesRepository",
    "SqlEventStoreRepository",
    "SqlUnitOfWork",
    "registrar_auditoria_lgpd_sql",
    "buscar_colaborador_por_id_sql",
    "listar_liderados_gestor_sql",
]

