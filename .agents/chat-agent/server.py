import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from aiohttp import web

BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ask import build_rag_chain  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("chat_agent_server")


@web.middleware
async def cors_middleware(request: web.Request, handler) -> web.StreamResponse:
    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Accept",
    }

    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors_headers)

    response = await handler(request)
    response.headers.update(cors_headers)
    return response


async def health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"}, status=200)


async def chat(request: web.Request) -> web.Response:
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return web.json_response(
            {"error": "Corpo da requisição inválido."},
            status=400,
        )

    if not isinstance(payload, dict):
        return web.json_response(
            {"error": "Envie um objeto JSON com o campo 'question'."},
            status=400,
        )

    question = payload.get("question")
    if not isinstance(question, str) or not question.strip():
        return web.json_response(
            {"error": "O campo 'question' deve ser uma string não vazia."},
            status=400,
        )

    try:
        rag_chain = request.app["rag_chain"]
        answer = await asyncio.to_thread(rag_chain.invoke, question.strip())
        return web.json_response({"answer": answer}, status=200)
    except Exception:
        logger.exception("Erro ao processar pergunta no chat-agent")
        return web.json_response(
            {"error": "Não foi possível obter resposta do assistente no momento."},
            status=500,
        )


def create_app() -> web.Application:
    app = web.Application(middlewares=[cors_middleware])
    rag_chain, _ = build_rag_chain()
    app["rag_chain"] = rag_chain

    app.router.add_get("/health", health)
    app.router.add_post("/api/chat", chat)
    return app


if __name__ == "__main__":
    host = os.environ.get("CHAT_AGENT_HOST", "127.0.0.1")
    port = int(os.environ.get("CHAT_AGENT_PORT", "8000"))
    web.run_app(create_app(), host=host, port=port)
