from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.settings import get_settings
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.services.document_service import DocumentService
from app.services.rag_service import get_rag_service
from app.services.state import StoredDocument, documents

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(file: UploadFile = File(...)):
    settings = get_settings()
    filename = DocumentService.safe_filename(file.filename)
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in settings.allowed_extensions:
        raise HTTPException(status_code=415, detail=f"Unsupported file type. Allowed: {sorted(settings.allowed_extensions)}")
    contents = await file.read()
    if len(contents) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="The file exceeds the configured upload size limit.")
    await file.seek(0)
    pages = await DocumentService.extract(file, extension)
    try:
        rag = get_rag_service()
        document_id = str(uuid4())
        chunks = rag.index(document_id, filename, pages)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Document indexing failed: {exc}") from exc
    item = StoredDocument(document_id, filename, extension, len(contents), chunks)
    documents.add(item)
    return item


@router.get("", response_model=DocumentListResponse)
def list_documents():
    return {"documents": documents.list()}


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str):
    if documents.get(document_id) is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    try:
        get_rag_service().vector_store.delete_document(document_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    documents.delete(document_id)

