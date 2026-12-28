import json
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.schemas.chat import (
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
    ConversationListResponse,
    ConversationResponse,
)
from app.services.rag_service import get_rag_service
from app.services.state import conversations

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/ask", response_model=ChatResponse)
def ask_question(request: ChatRequest):
    if request.conversation_id and conversations.get(request.conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    try:
        answer, sources = get_rag_service().answer(request.question, request.document_ids)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Unable to answer question: {exc}") from exc
    conversation_id = request.conversation_id or str(uuid4())
    if request.conversation_id is None:
        normalized_question = " ".join(request.question.split())
        title = normalized_question[:72]
        if len(normalized_question) > 72:
            title = f"{title.rstrip()}…"
        conversations.create(title or "New chat", conversation_id)
    conversations.append_exchange(conversation_id, request.question, answer, sources)
    return {"answer": answer, "sources": sources, "conversation_id": conversation_id}


@router.post("/ask/stream")
def ask_question_stream(request: ChatRequest):
    if request.conversation_id and conversations.get(request.conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    try:
        rag = get_rag_service()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    def events():
        conversation_id = request.conversation_id or str(uuid4())
        normalized_question = " ".join(request.question.split())
        title = normalized_question[:72]
        if len(normalized_question) > 72:
            title = f"{title.rstrip()}…"
        answer_parts: list[str] = []
        sources: list[dict] = []
        created_conversation = False
        saved = False
        try:
            for item in rag.stream_answer(request.question, request.document_ids):
                if item["type"] == "sources":
                    sources = item["sources"]
                    if request.conversation_id is None:
                        conversations.create(title or "New chat", conversation_id)
                        created_conversation = True
                    yield f"data: {json.dumps({'type': 'start', 'conversation_id': conversation_id, 'sources': sources})}\n\n"
                elif item["type"] == "token":
                    answer_parts.append(item["content"])
                    yield f"data: {json.dumps({'type': 'token', 'content': item['content']}, ensure_ascii=False)}\n\n"

            answer = "".join(answer_parts)
            conversations.append_exchange(conversation_id, request.question, answer, sources)
            saved = True
            yield f"data: {json.dumps({'type': 'done', 'conversation_id': conversation_id})}\n\n"
        except Exception as exc:
            if created_conversation and not saved:
                conversations.delete(conversation_id)
            yield f"data: {json.dumps({'type': 'error', 'detail': f'Unable to answer question: {exc}'})}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/conversations", response_model=ConversationListResponse)
def list_conversations():
    return {"conversations": conversations.list()}


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: str):
    conversation = conversations.get(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str):
    if conversations.get(conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    conversations.delete(conversation_id)


@router.get("/history", response_model=ChatHistoryResponse)
def get_history():
    return {"messages": conversations.all_messages()}

