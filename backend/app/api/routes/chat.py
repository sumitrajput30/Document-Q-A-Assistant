from fastapi import APIRouter, HTTPException

from app.core.settings import get_settings
from app.schemas.chat import ChatHistoryResponse, ChatRequest, ChatResponse
from app.services.rag_service import get_rag_service
from app.services.state import HistoryItem, history

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/ask", response_model=ChatResponse)
def ask_question(request: ChatRequest):
    try:
        answer, sources = get_rag_service().answer(request.question, request.document_ids)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Unable to answer question: {exc}") from exc
    history.extend([HistoryItem("user", request.question), HistoryItem("assistant", answer)])
    return {"answer": answer, "sources": sources}


@router.get("/history", response_model=ChatHistoryResponse)
def get_history():
    return {"messages": history}

