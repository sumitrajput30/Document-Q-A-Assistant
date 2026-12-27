import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { Bot, FileText, History, Menu, Moon, Plus, Send, Settings, ShieldCheck, Sparkles, Trash2, Upload, User, X } from 'lucide-react'
import { askQuestion, deleteDocument, DocumentItem, fetchDocuments, getApiErrorMessage, Message, uploadDocument } from './services/api'

const starter: Message = { role: 'assistant', content: 'Hello! I’m ready to answer questions from your documents. Upload a PDF, DOCX, or TXT file to get started.' }

export default function App() {
  const [documents, setDocuments] = useState<DocumentItem[]>([])
  const [messages, setMessages] = useState<Message[]>([starter])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [notice, setNotice] = useState('')
  const [dark, setDark] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => { fetchDocuments().then(setDocuments).catch(() => setNotice('The service could not be reached. Refresh and try again.')) }, [])
  const upload = async (file?: File) => {
    if (!file) return
    setNotice('Uploading and indexing…')
    try { const item = await uploadDocument(file); setDocuments((items) => [item, ...items]); setNotice(`${file.name} is ready for questions.`) }
    catch (error: any) { setNotice(error?.response?.data?.detail || 'Upload failed.') }
  }
  const send = async () => {
    const value = question.trim(); if (!value || loading) return
    setMessages((items) => [...items, { role: 'user', content: value }]); setQuestion(''); setLoading(true)
    try { const result = await askQuestion(value); setMessages((items) => [...items, { role: 'assistant', content: result.answer, sources: result.sources }]) }
    catch (error: unknown) { setMessages((items) => [...items, { role: 'assistant', content: getApiErrorMessage(error), error: true }]) }
    finally { setLoading(false) }
  }
  const remove = async (id: string) => { try { await deleteDocument(id); setDocuments((items) => items.filter((item) => item.id !== id)) } catch { setNotice('Could not delete that document.') } }
  return <div className={dark ? 'app dark' : 'app'}>
    <aside className={mobileOpen ? 'sidebar open' : 'sidebar'}>
      <div className="brand"><div className="brand-mark"><Sparkles size={18} /></div><span>DocuMind</span><button className="icon mobile-close" onClick={() => setMobileOpen(false)}><X size={18} /></button></div>
      <button className="new-chat" onClick={() => setMessages([starter])}><Plus size={18} /> New chat</button>
      <div className="side-section"><div className="section-label"><FileText size={14} /> Your documents <span>{documents.length}</span></div>
        <div className="doc-list">{documents.length ? documents.map((doc) => <div className="doc-row" key={doc.id}><FileText size={16} /><div className="doc-name" title={doc.filename}>{doc.filename}</div><button className="icon danger" onClick={() => remove(doc.id)}><Trash2 size={14} /></button></div>) : <div className="empty-side">No documents yet</div>}</div>
      </div>
      <div className="side-section history"><div className="section-label"><History size={14} /> Chat history</div><div className="history-item">Today <span>Just now</span></div></div>
      <div className="sidebar-bottom"><button className="side-link" onClick={() => setDark(!dark)}><Moon size={16} /> Appearance <span>{dark ? 'Dark' : 'Light'}</span></button><button className="side-link"><Settings size={16} /> Settings</button><div className="profile"><div className="avatar"><User size={15} /></div><div><b>Workspace</b><small>Personal account</small></div></div></div>
    </aside>
    <main className="main"><header><button className="icon menu" onClick={() => setMobileOpen(true)}><Menu size={20} /></button><div><div className="eyebrow">DOCUMENT INTELLIGENCE</div><h1>Chat with your documents</h1></div><div className="header-actions"><div className="secure"><ShieldCheck size={15} /> Private workspace</div><button className="theme icon" onClick={() => setDark(!dark)}><Moon size={18} /></button></div></header>
      <section className="chat-area">{messages.length === 1 && <div className="welcome"><div className="welcome-icon"><Bot size={28} /></div><h2>Ask anything about your files.</h2><p>Upload your knowledge base and get clear, cited answers in seconds.</p><div className="suggestions"><button onClick={() => setQuestion('Summarize the key points in my documents')}>Summarize key points <span>→</span></button><button onClick={() => setQuestion('What are the main recommendations?')}>Find recommendations <span>→</span></button></div></div>}
        <div className="messages">{messages.map((message, index) => <div className={`${message.role === 'user' ? 'message user' : 'message'}${message.error ? ' error-message' : ''}`} key={index}><div className="message-avatar">{message.role === 'user' ? <User size={15} /> : <Sparkles size={15} />}</div><div className="message-body"><div className="message-name">{message.role === 'user' ? 'You' : 'DocuMind'} <span>{message.role === 'assistant' && 'AI assistant'}</span></div><div className="markdown"><ReactMarkdown>{message.content}</ReactMarkdown></div>{message.error && <div className="error-hint">You can continue using the app after the quota resets.</div>}{message.sources?.length ? <div className="sources"><div className="source-title">Sources</div>{message.sources.map((source, i) => <div className="source" key={`${source.document_id}-${i}`}><FileText size={14} /><div><b>{source.filename}</b><small>{source.page ? `Page ${source.page}` : 'Document'} · {source.excerpt}</small></div></div>)}</div> : null}</div></div>)}{loading && <div className="message"><div className="message-avatar"><Sparkles size={15} /></div><div className="typing"><i></i><i></i><i></i></div></div>}</div>
      </section>
      <section className="composer-wrap"><label className="upload-zone"><Upload size={16} /> Drop files here or <u>browse</u><input type="file" accept=".pdf,.docx,.txt" onChange={(event) => upload(event.target.files?.[0])} /></label><div className="composer"><label className="attach-button" title="Upload a document"><Plus size={19} /><input type="file" accept=".pdf,.docx,.txt" onChange={(event) => upload(event.target.files?.[0])} /></label><input ref={inputRef} value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); send() } }} placeholder="Ask a question about your documents…" /><button className="send" disabled={!question.trim() || loading} onClick={send}><Send size={17} /></button></div><div className="composer-foot"><span>{notice || 'Answers are grounded in your uploaded documents'}</span><span>Press Enter to send</span></div></section>
    </main>
  </div>
}

