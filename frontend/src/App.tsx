import { MouseEvent, useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import {
  Bot,
  FileText,
  History,
  Menu,
  Moon,
  Plus,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
  Trash2,
  User,
  X,
} from 'lucide-react'
import {
  Conversation,
  deleteConversation,
  deleteDocument,
  DocumentItem,
  fetchConversation,
  fetchConversations,
  fetchDocuments,
  getApiErrorMessage,
  Message,
  Source,
  streamAnswer,
  uploadDocument,
} from './services/api'

const starter: Message = {
  role: 'assistant',
  content: 'Hello! I’m ready to answer questions from your documents. Upload a PDF, DOCX, or TXT file to get started.',
}

const formatDate = (value: string) => new Date(value).toLocaleDateString(undefined, {
  month: 'short',
  day: 'numeric',
})

export default function App() {
  const [documents, setDocuments] = useState<DocumentItem[]>([])
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([starter])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [notice, setNotice] = useState('')
  const [dark, setDark] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const chatGeneration = useRef(0)

  useEffect(() => {
    fetchDocuments()
      .then(setDocuments)
      .catch(() => setNotice('The service could not be reached. Refresh and try again.'))
    fetchConversations()
      .then(setConversations)
      .catch(() => setNotice('Could not load saved chat history.'))
  }, [])

  const startNewChat = () => {
    chatGeneration.current += 1
    setActiveConversationId(null)
    setMessages([starter])
    setQuestion('')
    setNotice('')
    setMobileOpen(false)
    inputRef.current?.focus()
  }

  const openConversation = async (id: string) => {
    const generation = ++chatGeneration.current
    setMobileOpen(false)
    try {
      const saved = await fetchConversation(id)
      if (generation !== chatGeneration.current) return
      setActiveConversationId(saved.id)
      setMessages(saved.messages.length ? saved.messages : [starter])
      setNotice('')
    } catch {
      if (generation === chatGeneration.current) setNotice('Could not open that conversation.')
    }
  }

  const upload = async (file?: File) => {
    if (!file) return
    setNotice('Uploading and indexing…')
    try {
      const item = await uploadDocument(file)
      setDocuments((items) => [item, ...items])
      setNotice(`${file.name} is ready for questions.`)
    } catch (error: any) {
      setNotice(error?.response?.data?.detail || 'Upload failed.')
    }
  }

  const send = async () => {
    const value = question.trim()
    if (!value || loading) return

    const generation = chatGeneration.current
    const currentConversationId = activeConversationId
    let sources: Source[] = []
    setMessages((items) => [
      ...items,
      { role: 'user', content: value },
      { role: 'assistant', content: '' },
    ])
    setQuestion('')
    setLoading(true)

    try {
      const result = await streamAnswer(
        value,
        currentConversationId,
        (id, answerSources) => {
          sources = answerSources
          if (generation === chatGeneration.current) setActiveConversationId(id)
        },
        (content) => {
          if (generation !== chatGeneration.current) return
          setMessages((items) => items.map((item, index) => (
            index === items.length - 1 && item.role === 'assistant'
              ? { ...item, content: item.content + content }
              : item
          )))
        },
      )
      if (generation === chatGeneration.current) {
        setActiveConversationId(result.conversation_id)
        setMessages((items) => items.map((item, index) => (
          index === items.length - 1 && item.role === 'assistant'
            ? { ...item, sources }
            : item
        )))
      }
      fetchConversations()
        .then(setConversations)
        .catch(() => setNotice('Your chat was saved, but the history list could not refresh.'))
    } catch (error: unknown) {
      if (generation === chatGeneration.current) {
        setMessages((items) => items.map((item, index) => (
          index === items.length - 1 && item.role === 'assistant'
            ? { ...item, content: getApiErrorMessage(error), error: true }
            : item
        )))
      }
    } finally {
      setLoading(false)
    }
  }

  const removeConversation = async (event: MouseEvent<HTMLButtonElement>, id: string) => {
    event.stopPropagation()
    try {
      await deleteConversation(id)
      setConversations((items) => items.filter((item) => item.id !== id))
      if (activeConversationId === id) startNewChat()
    } catch {
      setNotice('Could not delete that conversation.')
    }
  }

  const removeDocument = async (id: string) => {
    try {
      await deleteDocument(id)
      setDocuments((items) => items.filter((item) => item.id !== id))
    } catch {
      setNotice('Could not delete that document.')
    }
  }

  return (
    <div className={dark ? 'app dark' : 'app'}>
      <aside className={mobileOpen ? 'sidebar open' : 'sidebar'} aria-label="Workspace navigation">
        <div className="brand">
          <div className="brand-mark"><Sparkles size={18} /></div>
          <span>DocuMind</span>
          <button className="icon mobile-close" aria-label="Close navigation" onClick={() => setMobileOpen(false)}>
            <X size={18} />
          </button>
        </div>
        <button className="new-chat" onClick={startNewChat}>
          <Plus size={18} /> New chat
        </button>

        <div className="side-section">
          <div className="section-label"><FileText size={14} /> Your documents <span>{documents.length}</span></div>
          <div className="doc-list">
            {documents.length ? documents.map((doc) => (
              <div className="doc-row" key={doc.id}>
                <FileText size={16} />
                <div className="doc-name" title={doc.filename}>{doc.filename}</div>
                <button className="icon danger" aria-label={`Delete ${doc.filename}`} onClick={() => removeDocument(doc.id)}>
                  <Trash2 size={14} />
                </button>
              </div>
            )) : <div className="empty-side">No documents yet</div>}
          </div>
        </div>

        <div className="side-section history">
          <div className="section-label"><History size={14} /> Chat history</div>
          <div className="history-list">
            {conversations.length ? conversations.map((conversation) => (
              <div
                className={`history-entry${activeConversationId === conversation.id ? ' active' : ''}`}
                key={conversation.id}
              >
                <button className="history-item" onClick={() => openConversation(conversation.id)}>
                  <span className="history-title" title={conversation.title}>{conversation.title}</span>
                  <span className="history-date">{formatDate(conversation.updated_at)}</span>
                </button>
                <button
                  className="icon history-delete"
                  aria-label={`Delete conversation ${conversation.title}`}
                  onClick={(event) => removeConversation(event, conversation.id)}
                >
                  <Trash2 size={14} />
                </button>
              </div>
            )) : <div className="empty-side">Saved conversations will appear here</div>}
          </div>
        </div>

        <div className="sidebar-bottom">
          <button className="side-link" onClick={() => setDark(!dark)}>
            <Moon size={16} /> Appearance <span>{dark ? 'Dark' : 'Light'}</span>
          </button>
          <button className="side-link"><Settings size={16} /> Settings</button>
          <div className="profile">
            <div className="avatar"><User size={15} /></div>
            <div><b>Workspace</b><small>Personal account</small></div>
          </div>
        </div>
      </aside>

      {mobileOpen && (
        <button className="sidebar-backdrop" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />
      )}

      <main className="main">
        <header>
          <button className="icon menu" aria-label="Open navigation" aria-expanded={mobileOpen} onClick={() => setMobileOpen(true)}>
            <Menu size={20} />
          </button>
          <div>
            <div className="eyebrow">DOCUMENT INTELLIGENCE</div>
            <h1>Chat with your documents</h1>
          </div>
          <div className="header-actions">
            <div className="secure"><ShieldCheck size={15} /> Private workspace</div>
            <button className="theme icon" aria-label={dark ? 'Use light theme' : 'Use dark theme'} onClick={() => setDark(!dark)}>
              <Moon size={18} />
            </button>
          </div>
        </header>

        <section className="chat-area">
          {messages.length === 1 && (
            <div className="welcome">
              <div className="welcome-icon"><Bot size={28} /></div>
              <h2>Ask anything about your files.</h2>
              <p>Upload your knowledge base and get clear, cited answers in seconds.</p>
              <div className="suggestions">
                <button onClick={() => setQuestion('Summarize the key points in my documents')}>
                  Summarize key points <span>→</span>
                </button>
                <button onClick={() => setQuestion('What are the main recommendations?')}>
                  Find recommendations <span>→</span>
                </button>
              </div>
            </div>
          )}
          <div className="messages">
            {messages.map((message, index) => (
              <div
                className={`${message.role === 'user' ? 'message user' : 'message'}${message.error ? ' error-message' : ''}`}
                key={`${index}-${message.role}`}
              >
                <div className="message-avatar">
                  {message.role === 'user' ? <User size={15} /> : <Sparkles size={15} />}
                </div>
                <div className="message-body">
                  <div className="message-name">
                    {message.role === 'user' ? 'You' : 'DocuMind'}
                    <span>{message.role === 'assistant' && 'AI assistant'}</span>
                  </div>
                  <div className="markdown"><ReactMarkdown>{message.content}</ReactMarkdown></div>
                  {message.error && <div className="error-hint">You can try sending your question again.</div>}
                  {message.sources?.length ? (
                    <div className="sources">
                      <div className="source-title">Sources</div>
                      {message.sources.map((source, sourceIndex) => (
                        <div className="source" key={`${source.document_id}-${sourceIndex}`}>
                          <FileText size={14} />
                          <div>
                            <b>{source.filename}</b>
                            <small>{source.page ? `Page ${source.page}` : 'Document'} · {source.excerpt}</small>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : null}
                </div>
              </div>
            ))}
            {loading && (
              <div className="message">
                <div className="message-avatar"><Sparkles size={15} /></div>
                <div className="typing"><i /><i /><i /></div>
              </div>
            )}
          </div>
        </section>

        <section className="composer-wrap">
          <div className="composer">
            <label className="attach-button" title="Upload a document">
              <Plus size={19} />
              <input type="file" accept=".pdf,.docx,.txt" onChange={(event) => upload(event.target.files?.[0])} />
            </label>
            <input
              ref={inputRef}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault()
                  send()
                }
              }}
              placeholder="Ask a question about your documents…"
              aria-label="Ask a question about your documents"
            />
            <button className="send" aria-label="Send message" disabled={!question.trim() || loading} onClick={send}>
              <Send size={17} />
            </button>
          </div>
          <div className="composer-foot">
            <span>{notice || 'Answers are grounded in your uploaded documents'}</span>
            <span>Press Enter to send</span>
          </div>
        </section>
      </main>
    </div>
  )
}
