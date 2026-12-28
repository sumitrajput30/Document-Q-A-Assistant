# Document Q&A Assistant

A React and FastAPI application for asking questions about PDF, DOCX, and TXT files. It uses Gemini by default (or OpenAI), LangChain, and ChromaDB.

## Deploy to Render

This repository includes a Render Blueprint (`render.yaml`) and a multi-stage Dockerfile. The Blueprint deploys the frontend and API together at one URL and attaches a persistent disk for Chroma vectors and document metadata.

1. Push this repository to GitHub, GitLab, or Bitbucket.
2. In Render, choose **New → Blueprint**, connect the repository, and select `render.yaml`.
3. Enter `GEMINI_API_KEY` when Render prompts for it. The default model provider is Gemini. To use OpenAI instead, set `LLM_PROVIDER=openai` and `OPENAI_API_KEY` in the service environment.
4. Create the service and wait for `/health` to pass. Open the service URL to use the app.

The included service uses Render's Starter plan because persistent disks are available on paid web services. The 1 GB disk keeps vectors and the document list across restarts and deploys. Keep this service at one instance: local Chroma and SQLite storage are intended for a single instance and do not support horizontal scaling. Increase disk size if your indexed collection grows.

Set `CHROMA_PERSIST_DIRECTORY` and `METADATA_DATABASE_PATH` to paths under `/var/data` if you change the disk mount. Do not put API keys in the repository or frontend environment. Add them through the Render service's environment settings.

## Local development

Copy `.env.example` to `backend/.env` and set `GEMINI_API_KEY` (or configure OpenAI as described above). Then start the API:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. API documentation is at `http://localhost:8000/docs`.

## Configuration

See `.env.example` for supported settings. Important values include:

- `LLM_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_EMBEDDING_MODEL`
- `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_EMBEDDING_MODEL` when using OpenAI
- `CHROMA_PERSIST_DIRECTORY` and `METADATA_DATABASE_PATH` for persistent data
- `MAX_UPLOAD_SIZE_MB`, `ALLOWED_FILE_TYPES`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, and `RETRIEVER_TOP_K`
- `FRONTEND_URL` and comma-separated `ALLOWED_ORIGINS` for cross-origin local or custom deployments

The API exposes `GET /health`, `POST /api/documents/upload`, `GET /api/documents`, `DELETE /api/documents/{id}`, `POST /api/chat/ask`, `GET /api/chat/conversations`, `GET /api/chat/conversations/{id}`, `DELETE /api/chat/conversations/{id}`, and `GET /api/chat/history`.

## Deployment scope

This is a single shared workspace and does not include user accounts or access control. Anyone who can reach the public service can use its document and chat endpoints. Add authentication before uploading confidential documents or opening the service to an untrusted audience. Conversations, document metadata, and vector data persist on the Render disk. Chat history uses the same SQLite database configured by `METADATA_DATABASE_PATH`.
