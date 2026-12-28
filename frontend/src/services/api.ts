import axios from 'axios'

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8000' : '') })
export type DocumentItem = { id: string; filename: string; file_type: string; size_bytes: number; chunks: number; created_at: string }
export type Source = { document_id: string; filename: string; page?: number | null; excerpt: string }
export type Message = { role: 'user' | 'assistant'; content: string; sources?: Source[]; error?: boolean }
export type Conversation = { id: string; title: string; created_at: string; updated_at: string }
export type SavedConversation = Conversation & { messages: Message[] }
export const fetchDocuments = async () => (await api.get<{ documents: DocumentItem[] }>('/api/documents')).data.documents
export const fetchConversations = async () => (await api.get<{ conversations: Conversation[] }>('/api/chat/conversations')).data.conversations
export const fetchConversation = async (id: string) => (await api.get<SavedConversation>(`/api/chat/conversations/${id}`)).data
export const deleteConversation = async (id: string) => api.delete(`/api/chat/conversations/${id}`)
export const uploadDocument = async (file: File) => {
  const formData = new FormData()
  formData.append('file', file)
  return (await api.post<DocumentItem>('/api/documents/upload', formData)).data
}
export const deleteDocument = async (id: string) => api.delete(`/api/documents/${id}`)
export const askQuestion = async (question: string, conversationId?: string) => (
  await api.post<{ answer: string; sources: Source[]; conversation_id: string }>(
    '/api/chat/ask', { question, conversation_id: conversationId },
  )
).data

export const streamAnswer = async (
  question: string,
  conversationId: string | null,
  onStart: (id: string, sources: Source[]) => void,
  onToken: (content: string) => void,
) => {
  const baseURL = api.defaults.baseURL || window.location.origin
  const endpoint = new URL('/api/chat/ask/stream', baseURL)
  const response = await fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ question, conversation_id: conversationId }),
  })

  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(String(body.detail || `The request failed (${response.status}).`))
  }
  if (!response.body) throw new Error('This browser could not open the streamed response.')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let finalConversationId = conversationId || ''

  const handleEvent = (block: string) => {
    const data = block.split('\n').find((line) => line.startsWith('data:'))?.slice(5).trim()
    if (!data) return
    const event = JSON.parse(data) as {
      type: 'start' | 'token' | 'done' | 'error'
      conversation_id?: string
      sources?: Source[]
      content?: string
      detail?: string
    }
    if (event.type === 'start' && event.conversation_id) {
      finalConversationId = event.conversation_id
      onStart(event.conversation_id, event.sources || [])
    } else if (event.type === 'token' && event.content) {
      onToken(event.content)
    } else if (event.type === 'error') {
      throw new Error(event.detail || 'The AI service could not complete that request.')
    }
  }

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n')
      let boundary = buffer.indexOf('\n\n')
      while (boundary !== -1) {
        handleEvent(buffer.slice(0, boundary))
        buffer = buffer.slice(boundary + 2)
        boundary = buffer.indexOf('\n\n')
      }
    }
    buffer += decoder.decode().replace(/\r\n/g, '\n')
    if (buffer.trim()) handleEvent(buffer)
  } finally {
    reader.releaseLock()
  }

  return { conversation_id: finalConversationId }
}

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
  if (error instanceof Error && error.message) return error.message
  return 'The service could not be reached. Check your connection and try again.'
}

