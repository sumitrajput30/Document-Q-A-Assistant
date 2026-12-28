from functools import lru_cache

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.settings import Settings, get_settings
from app.services.vector_store import VectorStoreService


class RAGService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.vector_store = VectorStoreService(settings)
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap
        )
        if settings.llm_provider == "gemini":
            if not settings.gemini_api_key:
                raise RuntimeError("GEMINI_API_KEY is not configured.")
            self.llm = ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                temperature=0,
                timeout=settings.llm_timeout_seconds,
                max_retries=settings.llm_max_retries,
            )
        else:
            self.llm = ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0,
                timeout=settings.llm_timeout_seconds,
                max_retries=settings.llm_max_retries,
            )

    def index(self, document_id: str, filename: str, pages: list[tuple[str, int | None]]) -> int:
        documents: list[Document] = []
        for text, page in pages:
            for chunk in self.splitter.split_text(text):
                documents.append(Document(page_content=chunk, metadata={
                    "document_id": document_id, "filename": filename, "page": page,
                }))
        if not documents:
            raise ValueError("The document produced no text chunks.")
        self.vector_store.add_documents(documents)
        return len(documents)

    def answer(self, question: str, document_ids: list[str] | None = None):
        matches = self.vector_store.search(question, document_ids)
        if not matches:
            return "I couldn’t find relevant information in the uploaded documents.", []
        context = "\n\n---\n\n".join(doc.page_content for doc, _ in matches)
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You answer questions using only the supplied document context. "
             "If the answer is not present, say so clearly. Do not invent facts.\n\nContext:\n{context}"),
            ("human", "{question}"),
        ])
        response = (prompt | self.llm).invoke({"context": context, "question": question})
        sources = [{
            "document_id": doc.metadata["document_id"],
            "filename": doc.metadata["filename"],
            "page": doc.metadata.get("page"),
            "excerpt": doc.page_content[:240],
        } for doc, _ in matches]
        return response.content, sources

    def stream_answer(self, question: str, document_ids: list[str] | None = None):
        matches = self.vector_store.search(question, document_ids)
        sources = [{
            "document_id": doc.metadata["document_id"],
            "filename": doc.metadata["filename"],
            "page": doc.metadata.get("page"),
            "excerpt": doc.page_content[:240],
        } for doc, _ in matches]
        yield {"type": "sources", "sources": sources}
        if not matches:
            yield {"type": "token", "content": "I couldn't find relevant information in the uploaded documents."}
            return

        context = "\n\n---\n\n".join(doc.page_content for doc, _ in matches)
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You answer questions using only the supplied document context. "
             "If the answer is not present, say so clearly. Do not invent facts.\n\nContext:\n{context}"),
            ("human", "{question}"),
        ])
        for chunk in (prompt | self.llm).stream({"context": context, "question": question}):
            if isinstance(chunk.content, str) and chunk.content:
                yield {"type": "token", "content": chunk.content}


@lru_cache(maxsize=1)
def get_rag_service() -> RAGService:
    return RAGService(get_settings())

