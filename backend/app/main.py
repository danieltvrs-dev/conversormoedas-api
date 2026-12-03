from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.config import CORS_ORIGINS
from app.database import criar_tabelas
from app.models import conversao  # importado para registrar a tabela no SQLAlchemy
from app.routers import cambio, historico

criar_tabelas()

app = FastAPI(title="API de Conversão de Moedas")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(SQLAlchemyError)
def banco_indisponivel(request: Request, erro: SQLAlchemyError):
    # O banco caiu no meio de uma requisição: responde 503 em vez de 500.
    return JSONResponse(
        status_code=503,
        content={"detail": "Histórico indisponível no momento: banco de dados fora do ar."},
    )


app.include_router(cambio.router)
app.include_router(historico.router)


@app.get("/")
def raiz():
    return {"mensagem": "API de Conversão de Moedas está no ar"}
