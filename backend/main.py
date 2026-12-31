import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from langchain_openai import ChatOpenAI
from openai import OpenAIError

from .chat import ChatRequest, ChatResponse, build_graph
from .index import KnowledgeBase

ROOT = Path(__file__).resolve().parents[1]


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv(ROOT / ".env")
    key = os.getenv("OPENAI_API_KEY", "").strip()
    model = ChatOpenAI(
        api_key=key, model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        timeout=30, max_retries=1, max_tokens=1000,
    ) if key else None
    k = int(os.getenv("RAG_TOP_K", "3"))
    if not 1 <= k <= 10:
        raise ValueError("RAG_TOP_K must be between 1 and 10")
    app.state.index = KnowledgeBase(ROOT / "data", Path(os.getenv("CHROMA_DIR", ROOT / ".chroma")))
    app.state.graph = build_graph(app.state.index, k, model)
    app.state.mode = "openai" if key else "demo"
    yield


app = FastAPI(title="연애 시뮬레이션 RAG", lifespan=lifespan)


@app.get("/health")
def health():
    return {"mode": app.state.mode, "chunks": app.state.index.count()}


@app.post("/chat")
def chat(req: ChatRequest) -> ChatResponse:
    try:
        result = app.state.graph.invoke({"request": req})
    except OpenAIError as exc:
        raise HTTPException(502, "모델 호출에 실패했습니다. API 키와 모델 설정을 확인해 주세요.") from exc
    return ChatResponse(reply=result["reply"], sources=result["sources"], mode=app.state.mode)


@app.get("/")
def home():
    return RedirectResponse("/setup.html")


app.mount("/", StaticFiles(directory=ROOT / "frontend"))
