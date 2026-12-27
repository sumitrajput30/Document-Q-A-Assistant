import axios from 'axios'

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8000' : '') })
export type DocumentItem = { id: string; filename: string; file_type: string; size_bytes: number; chunks: number; created_at: string }
export type Source = { document_id: string; filename: string; page?: number | null; excerpt: string }
export type Message = { role: 'user' | 'assistant'; content: string; sources?: Source[]; error?: boolean }
export const fetchDocuments = async () => (await api.get<{ documents: DocumentItem[] }>('/api/documents')).data.documents
export const uploadDocument = async (file: File) => {
  const formData = new FormData()
  formData.append('file', file)
  return (await api.post<DocumentItem>('/api/documents/upload', formData)).data
}
export const deleteDocument = async (id: string) => api.delete(`/api/documents/${id}`)
export const askQuestion = async (question: string) => (await api.post<{ answer: string; sources: Source[] }>('/api/chat/ask', { question })).data

export const getApiErrorMessage = (error: unknown) => {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status
    const detail = String(error.response?.data?.detail || '')
    if (status === 429 || detail.includes('quota') || detail.includes('Quota exceeded')) {
      return 'Daily AI quota reached. Your Gemini free-tier limit has been used. Please try again after the reset time or enable billing in Google AI Studio.'
    }
    if (status === 503) return 'The AI service is not configured or temporarily unavailable. Check the backend environment and try again.'
    if (status === 502) return 'The AI service could not complete that request. Please try again in a moment.'
    return detail || 'Something went wrong. Please try again.'
  }
  return 'The service could not be reached. Check your connection and try again.'
}

