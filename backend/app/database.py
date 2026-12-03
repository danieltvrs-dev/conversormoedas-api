import logging
import time

from fastapi import HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL

logger = logging.getLogger("uvicorn.error")

Base = declarative_base()


def _criar_engine():
    if not DATABASE_URL:
        return None
    opcoes = {"pool_pre_ping": True}
    if DATABASE_URL.startswith("postgres"):
        # Evita que uma conexão travada segure a requisição (ou a subida da API).
        opcoes["connect_args"] = {"connect_timeout": 5}
    return create_engine(DATABASE_URL, **opcoes)


engine = _criar_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False) if engine else None
_tabelas_criadas = False


def criar_tabelas(tentativas=3, espera=2) -> bool:
    """Cria as tabelas sem derrubar a API se o banco estiver fora do ar.

    Retorna True quando o banco está pronto. Se falhar, a API sobe mesmo
    assim (o câmbio não depende do banco) e uma nova tentativa é feita
    na próxima requisição ao histórico.
    """
    global _tabelas_criadas
    if _tabelas_criadas:
        return True
    if engine is None:
        logger.warning("DATABASE_URL não configurada: histórico desativado.")
        return False

    for tentativa in range(1, tentativas + 1):
        try:
            Base.metadata.create_all(bind=engine)
            _tabelas_criadas = True
            return True
        except SQLAlchemyError as erro:
            logger.warning(
                "Banco indisponível (tentativa %d/%d): %s",
                tentativa,
                tentativas,
                erro.__class__.__name__,
            )
            if tentativa < tentativas:
                time.sleep(espera)

    logger.error("Banco indisponível: a API segue no ar sem o histórico.")
    return False


def _banco_indisponivel():
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Histórico indisponível no momento: banco de dados fora do ar.",
    )


def get_db():
    if not criar_tabelas(tentativas=1):
        raise _banco_indisponivel()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
