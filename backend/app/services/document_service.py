import io
from pathlib import Path

from docx import Document as DocxDocument
from fastapi import HTTPException, UploadFile
from pypdf import PdfReader


class DocumentService:
    @staticmethod
    async def extract(upload: UploadFile, extension: str) -> list[tuple[str, int | None]]:
        content = await upload.read()
        if not content:
            raise HTTPException(status_code=400, detail="The uploaded file is empty.")
        try:
            if extension == "pdf":
                reader = PdfReader(io.BytesIO(content))
                pages = [(page.extract_text() or "", index + 1) for index, page in enumerate(reader.pages)]
            elif extension == "docx":
                document = DocxDocument(io.BytesIO(content))
                text = "\n".join(paragraph.text for paragraph in document.paragraphs)
                pages = [(text, None)]
            else:
                pages = [(content.decode("utf-8-sig"), None)]
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not read the document: {exc}") from exc
        if not any(text.strip() for text, _ in pages):
            raise HTTPException(status_code=400, detail="The document contains no readable text.")
        return pages

    @staticmethod
    def safe_filename(filename: str | None) -> str:
        return Path(filename or "document").name

