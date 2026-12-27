from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.core.settings import Settings


class VectorStoreService:
    def __init__(self, settings: Settings):
        if settings.llm_provider == "gemini":
            if not settings.gemini_api_key:
                raise RuntimeError("GEMINI_API_KEY is not configured.")
            embeddings = GoogleGenerativeAIEmbeddings(
                model=settings.gemini_embedding_model,
                google_api_key=settings.gemini_api_key,
            )
        else:
            if not settings.openai_api_key:
                raise RuntimeError("OPENAI_API_KEY is not configured.")
            embeddings = OpenAIEmbeddings(
                model=settings.openai_embedding_model,
                api_key=settings.openai_api_key,
            )
        settings.chroma_path.mkdir(parents=True, exist_ok=True)
        self.settings = settings
        self.store = Chroma(
            collection_name=settings.chroma_collection_name,
            embedding_function=embeddings,
            persist_directory=str(settings.chroma_path),
        )

    def add_documents(self, documents):
        self.store.add_documents(documents)

    def delete_document(self, document_id: str):
        self.store.delete(where={"document_id": document_id})

    def search(self, query: str, document_ids: list[str] | None = None):
        search_filter = {"document_id": {"$in": document_ids}} if document_ids else None
        return self.store.similarity_search_with_score(query, k=self.settings.retriever_top_k, filter=search_filter)

