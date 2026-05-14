import { useState, useRef, useEffect, useCallback, memo } from 'react'
import { Send, Loader2, Plus, Trash2, History, X, Wrench, Bot, User, Zap, ShieldAlert, HelpCircle, Check, XCircle, MessageSquare } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import {
  sendChatMessageStream,
  fetchChatSessions,
  fetchSessionHistory,
  deleteChatSession,
} from '../services/api'
import type { ChatMessage, ChatSession, ReflectionData, PendingAction } from '../types'

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [sessions, setSessions] = useState<ChatSession[]>([])
  const [mobileHistoryOpen, setMobileHistoryOpen] = useState(false)
  const [toolsUsed, setToolsUsed] = useState<string[]>([])
  const [streamStatus, setStreamStatus] = useState<string | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const streamContentRef = useRef('')

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const loadSessions = useCallback(() => {
    fetchChatSessions().then(setSessions).catch(() => {})
  }, [])

  useEffect(() => { loadSessions() }, [loadSessions])

  const handleNewChat = () => {
    setSessionId(null); setMessages([]); setToolsUsed([]); setError(null)
  }

  const handleLoadSession = async (sid: string) => {
    setSessionId(sid); setError(null); setToolsUsed([])
    try {
      const history = await fetchSessionHistory(sid)
      setMessages(history.filter((m) => m.content).map((m) => ({
        role: m.role as 'user' | 'assistant', content: m.content ?? '',
      })))
    } catch { setError('Failed to load session history') }
    setMobileHistoryOpen(false)
  }

  const handleDeleteSession = async (sid: string) => {
    try { await deleteChatSession(sid); if (sessionId === sid) handleNewChat(); loadSessions() }
    catch { setError('Failed to delete session') }
  }

  const handleSend = async (directMessage?: string) => {
    const text = directMessage ?? input.trim()
    if (!text || loading) return
    if (!directMessage) setInput('')
    const userMsg: ChatMessage = { role: 'user', content: text }
    setMessages((prev) => [...prev, userMsg])
    setLoading(true); setError(null); setStreamStatus(null)
    streamContentRef.current = ''
    let msgAdded = false
    let finalTools: string[] = []
    let finalReflection: ReflectionData | null = null
    let finalPending: PendingAction | null = null

    try {
      await sendChatMessageStream(
        { message: text, session_id: sessionId },
        {
          onSessionId: (sid) => setSessionId(sid),
          onToken: (tok) => {
            streamContentRef.current += tok
            const content = streamContentRef.current
            if (!msgAdded) {
              msgAdded = true
              setMessages((prev) => [...prev, { role: 'assistant', content }])
              setStreamStatus(null)
            } else {
              setMessages((prev) => {
                const updated = [...prev]
                updated[updated.length - 1] = { ...updated[updated.length - 1], content }
                return updated
              })
            }
          },
          onStatus: (s) => setStreamStatus(s),
          onToolsUsed: (tools) => { finalTools = tools; setToolsUsed(tools) },
          onReflection: (data) => { finalReflection = data },
          onPendingAction: (data) => { finalPending = data },
          onDone: () => {
            setMessages((prev) => {
              const updated = [...prev]
              const last = updated[updated.length - 1]
              if (last?.role === 'assistant') {
                updated[updated.length - 1] = {
                  ...last,
                  toolsUsed: finalTools.length > 0 ? finalTools : undefined,
                  reflection: finalReflection,
                  pendingAction: finalPending,
                }
              }
              return updated
            })
            setStreamStatus(null)
            loadSessions()
          },
          onError: (msg) => setError(msg),
        },
      )
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to get response')
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() }
  }

  return (
    <div id="chat_page" className="flex h-[calc(100vh-8rem)] gap-4">
      <div id="chat_history_panel" className="hidden w-64 shrink-0 flex-col rounded-2xl border border-rm-border bg-white lg:flex">
        <div id="chat_history_header" className="flex items-center justify-between border-b border-rm-border px-4 py-3">
          <h3 id="chat_history_title" className="text-sm font-semibold text-rm-text">Conversations</h3>
          <button id="chat_history_new_btn" onClick={handleNewChat} className="flex h-7 w-7 items-center justify-center rounded-lg text-rm-textDim transition-colors hover:bg-rm-bgAlt hover:text-rm-text" title="New Chat">
            <Plus className="h-4 w-4" />
          </button>
        </div>
        <div id="chat_history_list" className="flex-1 space-y-0.5 overflow-y-auto p-2">
          {sessions.length === 0 ? (
            <div id="chat_history_empty" className="flex flex-col items-center justify-center py-10 text-center">
              <MessageSquare className="mb-2 h-8 w-8 text-rm-textDim/40" />
              <p id="chat_history_empty_text" className="text-xs text-rm-textDim">No conversations yet</p>
            </div>
          ) : (
            sessions.map((s) => (
              <div key={s.session_id} id={`chat_history_item_${s.session_id}`}
                className={`group flex items-center gap-2 rounded-xl px-3 py-2 text-[13px] transition-all ${
                  sessionId === s.session_id
                    ? 'bg-rm-bgAlt font-medium text-rm-text'
                    : 'text-rm-textMuted hover:bg-rm-bgAlt hover:text-rm-text'
                }`}>
                <MessageSquare className="h-3.5 w-3.5 shrink-0 text-rm-textDim" />
                <button id={`chat_history_load_${s.session_id}`} className="min-w-0 flex-1 truncate text-left" onClick={() => handleLoadSession(s.session_id)}>
                  {s.title || 'Untitled'}
                </button>
                <button id={`chat_history_delete_${s.session_id}`}
                  className="shrink-0 rounded-md p-0.5 opacity-0 transition-all hover:bg-rm-dangerMuted hover:text-rm-danger group-hover:opacity-100"
                  onClick={(e) => { e.stopPropagation(); handleDeleteSession(s.session_id) }}>
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))
          )}
        </div>
      </div>

      {mobileHistoryOpen && (
        <>
          <div id="chat_mobile_overlay" className="fixed inset-0 z-40 bg-black/15 backdrop-blur-sm lg:hidden animate-fade-in" onClick={() => setMobileHistoryOpen(false)} />
          <aside id="chat_mobile_history" className="fixed inset-y-0 left-0 z-50 w-72 border-r border-rm-border bg-white p-4 lg:hidden animate-slide-in-left">
            <div id="chat_mobile_history_header" className="mb-4 flex items-center justify-between">
              <h3 id="chat_mobile_history_title" className="text-sm font-semibold text-rm-text">Conversations</h3>
              <button id="chat_mobile_history_close" onClick={() => setMobileHistoryOpen(false)} className="btn-ghost"><X className="h-4 w-4" /></button>
            </div>
            <button id="chat_mobile_history_new" className="mb-4 flex w-full items-center gap-2 rounded-xl border border-dashed border-rm-borderHover px-3 py-2.5 text-sm text-rm-textMuted transition-colors hover:border-rm-primary hover:bg-rm-primaryMuted hover:text-rm-primary"
              onClick={() => { handleNewChat(); setMobileHistoryOpen(false) }}>
              <Plus className="h-4 w-4" /> New Chat
            </button>
            <div id="chat_mobile_history_list" className="space-y-1 overflow-y-auto">
              {sessions.length === 0 ? (
                <p id="chat_mobile_history_empty" className="py-4 text-center text-xs text-rm-textDim">No conversations yet</p>
              ) : (
                sessions.map((s) => (
                  <div key={s.session_id} id={`chat_mobile_session_${s.session_id}`}
                    className={`group flex items-center justify-between rounded-xl px-3 py-2.5 text-sm transition-all ${
                      sessionId === s.session_id ? 'bg-rm-bgAlt text-rm-text' : 'text-rm-textMuted hover:bg-rm-bgAlt hover:text-rm-text'
                    }`}>
                    <button id={`chat_mobile_session_btn_${s.session_id}`} className="flex-1 truncate text-left" onClick={() => handleLoadSession(s.session_id)}>
                      {s.title || 'Untitled'}
                    </button>
                    <button id={`chat_mobile_session_del_${s.session_id}`}
                      className="ml-2 rounded-lg p-1 opacity-0 transition-all hover:bg-rm-dangerMuted hover:text-rm-danger group-hover:opacity-100"
                      onClick={(e) => { e.stopPropagation(); handleDeleteSession(s.session_id) }}>
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </aside>
        </>
      )}

      <div id="chat_main" className="flex flex-1 flex-col">
        <div id="chat_header" className="mb-4 flex items-center justify-between">
          <div id="chat_header_text">
            <h2 id="chat_title" className="text-lg font-semibold text-rm-text">AI Recruitment Agent</h2>
            <p id="chat_subtitle" className="text-xs text-rm-textDim">Autonomous agent with tool access to your database</p>
          </div>
          <div id="chat_header_actions" className="flex gap-2">
            <button id="chat_history_toggle" className="btn-ghost lg:hidden" onClick={() => setMobileHistoryOpen(true)}>
              <History className="h-4 w-4" />
            </button>
            <button id="chat_new_btn" className="btn-primary text-sm" onClick={handleNewChat}>
              <Plus className="h-4 w-4" /> New Chat
            </button>
          </div>
        </div>

        {toolsUsed.length > 0 && (
          <div id="chat_tools_badge" className="mb-3 flex items-center gap-2 rounded-xl border border-rm-border bg-white px-3 py-2">
            <Wrench className="h-3.5 w-3.5 text-rm-textDim" />
            <span id="chat_tools_label" className="text-[10px] font-semibold uppercase tracking-wider text-rm-textDim">Tools used:</span>
            {toolsUsed.map((t) => (
              <span key={t} className="badge">{t}</span>
            ))}
          </div>
        )}

        <div id="chat_messages" className="flex-1 space-y-4 overflow-y-auto rounded-2xl border border-rm-border bg-white p-4">
          {messages.length === 0 ? <EmptyState /> : (
            messages.map((msg, index) => (
              <MessageBubble key={index} msg={msg} index={index}
                isLast={index === messages.length - 1} disabled={loading}
                onActionRespond={handleSend} />
            ))
          )}
          {loading && !streamContentRef.current && (
            <div id="chat_loading" className="flex items-start gap-3">
              <div id="chat_loading_avatar" className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-purple-600">
                <Bot className="h-4 w-4 text-white" />
              </div>
              <div id="chat_loading_bubble" className="flex items-center gap-2 rounded-2xl rounded-tl-md border border-rm-border bg-rm-bgAlt px-4 py-3 text-sm text-rm-textDim">
                <Loader2 className="h-4 w-4 animate-spin text-rm-primary" />
                {streamStatus || 'Agent is thinking...'}
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {error && (
          <div id="chat_error" className="mt-2 rounded-xl border border-rm-danger/20 bg-rm-dangerMuted px-4 py-2 text-sm text-rm-danger animate-slide-up">
            {error}
          </div>
        )}

        <div id="chat_input_area" className="mt-4 flex gap-2">
          <textarea
            id="chat_input" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={handleKeyDown}
            placeholder="Ask the agent anything about candidates, jobs, or matching..."
            rows={1} className="input-field resize-none" disabled={loading}
          />
          <button id="chat_send_btn" className="btn-primary self-end px-4" onClick={() => handleSend()} disabled={!input.trim() || loading}>
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  )
}

function EmptyState() {
  return (
    <div id="chat_empty" className="flex h-full flex-col items-center justify-center text-center">
      <div id="chat_empty_icon_wrap" className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-500 to-purple-600 shadow-soft">
        <Bot id="chat_empty_icon" className="h-7 w-7 text-white" />
      </div>
      <h3 id="chat_empty_title" className="text-base font-semibold text-rm-text">AI Recruitment Agent</h3>
      <p id="chat_empty_desc" className="mt-2 max-w-md text-sm leading-relaxed text-rm-textDim">
        This agent can search candidates, match resumes to jobs, rank applicants, and answer
        recruitment questions. It decides which tools to use automatically.
      </p>
      <div id="chat_empty_examples" className="mt-6 grid gap-2 text-left text-sm sm:grid-cols-2">
        {[
          'Find Python developers with 3+ years experience',
          'Match resume #1 against job #2',
          'Rank all candidates for Senior Engineer',
          'How many candidates do we have?',
        ].map((example, i) => (
          <div key={i} id={`chat_example_${i}`} className="cursor-default rounded-xl border border-rm-border bg-rm-bgAlt px-4 py-3 text-rm-textMuted transition-all hover:shadow-soft hover:text-rm-text">
            {example}
          </div>
        ))}
      </div>
    </div>
  )
}

function MessageBubble({ msg, index, isLast, disabled, onActionRespond }: {
  msg: ChatMessage; index: number; isLast: boolean; disabled: boolean
  onActionRespond: (text: string) => void
}) {
  const isUser = msg.role === 'user'
  return (
    <div id={`chat_message_${index}`} className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : ''} animate-slide-up`}>
      <div id={`chat_avatar_${index}`} className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
        isUser ? 'bg-rm-primaryMuted' : 'bg-gradient-to-br from-violet-500 to-purple-600'
      }`}>
        {isUser ? <User className="h-4 w-4 text-rm-primary" /> : <Bot className="h-4 w-4 text-white" />}
      </div>
      <div id={`chat_bubble_${index}`} className={`max-w-[75%] rounded-2xl px-4 py-3 text-sm ${
        isUser
          ? 'rounded-tr-md bg-rm-primary text-white'
          : 'rounded-tl-md border border-rm-border bg-rm-bgAlt text-rm-text'
      }`}>
        <div id={`chat_bubble_text_${index}`} className={`chat-markdown ${isUser ? 'chat-markdown-user' : ''}`}>
          <MarkdownContent content={msg.content} />
        </div>
        {msg.toolsUsed && msg.toolsUsed.length > 0 && (
          <div id={`chat_bubble_tools_${index}`} className={`mt-2.5 flex flex-wrap items-center gap-1.5 border-t pt-2 ${isUser ? 'border-white/20' : 'border-rm-border'}`}>
            <Wrench className="h-3 w-3 text-rm-textDim" />
            {msg.toolsUsed.map((t) => (
              <span key={t} className={`rounded-md px-1.5 py-0.5 text-[10px] font-medium ${isUser ? 'bg-white/15' : 'bg-rm-primaryMuted text-rm-primary'}`}>{t}</span>
            ))}
          </div>
        )}
        {msg.reflection && (
          <div id={`chat_bubble_reflection_${index}`} className={`mt-2 flex items-center gap-2 border-t pt-2 ${isUser ? 'border-white/20' : 'border-rm-border'}`}>
            <Zap className="h-3 w-3 text-rm-accent" />
            <span className="text-[10px] font-semibold uppercase tracking-wider text-rm-textDim">Quality</span>
            <ReflectionBadge label="Overall" score={msg.reflection.overall} />
            <ReflectionBadge label="Complete" score={msg.reflection.completeness} />
            <ReflectionBadge label="Accurate" score={msg.reflection.accuracy} />
          </div>
        )}
        {msg.pendingAction && isLast && (
          msg.pendingAction.type === 'confirmation'
            ? <ConfirmationCard action={msg.pendingAction} disabled={disabled} onRespond={onActionRespond} />
            : <ClarificationCard action={msg.pendingAction} disabled={disabled} onRespond={onActionRespond} />
        )}
      </div>
    </div>
  )
}

function ReflectionBadge({ label, score }: { label: string; score: number }) {
  const color = score >= 8 ? 'bg-rm-successMuted text-rm-success' : score >= 6 ? 'bg-rm-accentMuted text-rm-accent' : 'bg-rm-dangerMuted text-rm-danger'
  return (
    <span id={`reflection_badge_${label.toLowerCase()}`} className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${color}`}>
      {label} {score}/10
    </span>
  )
}

function ConfirmationCard({ action, disabled, onRespond }: {
  action: PendingAction; disabled: boolean; onRespond: (text: string) => void
}) {
  return (
    <div id="chat_hitl_confirm" className="mt-3 rounded-xl border border-rm-accent/20 bg-rm-accentMuted p-3 animate-slide-up">
      <div id="chat_hitl_confirm_header" className="mb-2 flex items-center gap-2">
        <ShieldAlert className="h-4 w-4 text-rm-accent" />
        <span id="chat_hitl_confirm_label" className="text-xs font-bold uppercase tracking-wider text-rm-accent">Confirmation Required</span>
      </div>
      {action.impact && (
        <p id="chat_hitl_confirm_impact" className="mb-3 text-xs text-rm-textMuted">{action.impact}</p>
      )}
      <div id="chat_hitl_confirm_actions" className="flex gap-2">
        <button id="chat_hitl_confirm_yes" disabled={disabled}
          className="flex items-center gap-1.5 rounded-lg bg-rm-primary px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-rm-primaryHover disabled:opacity-50"
          onClick={() => onRespond('Yes, proceed.')}>
          <Check className="h-3.5 w-3.5" /> Confirm
        </button>
        <button id="chat_hitl_confirm_no" disabled={disabled}
          className="flex items-center gap-1.5 rounded-lg border border-rm-border px-3 py-1.5 text-xs font-semibold text-rm-textMuted transition-colors hover:bg-rm-bgAlt disabled:opacity-50"
          onClick={() => onRespond('No, cancel that.')}>
          <XCircle className="h-3.5 w-3.5" /> Cancel
        </button>
      </div>
    </div>
  )
}

function ClarificationCard({ action, disabled, onRespond }: {
  action: PendingAction; disabled: boolean; onRespond: (text: string) => void
}) {
  return (
    <div id="chat_hitl_clarify" className="mt-3 rounded-xl border border-rm-primary/20 bg-rm-primaryMuted p-3 animate-slide-up">
      <div id="chat_hitl_clarify_header" className="mb-2 flex items-center gap-2">
        <HelpCircle className="h-4 w-4 text-rm-primary" />
        <span id="chat_hitl_clarify_label" className="text-xs font-bold uppercase tracking-wider text-rm-primary">Clarification Needed</span>
      </div>
      {action.options && action.options.length > 0 && (
        <div id="chat_hitl_clarify_options" className="flex flex-wrap gap-2">
          {action.options.map((opt, i) => (
            <button key={i} id={`chat_hitl_option_${i}`} disabled={disabled}
              className="rounded-lg border border-rm-border bg-white px-3 py-1.5 text-xs font-medium text-rm-text transition-all hover:border-rm-primary hover:bg-rm-primaryMuted disabled:opacity-50"
              onClick={() => onRespond(opt)}>
              {opt}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

const MarkdownContent = memo(function MarkdownContent({ content }: { content: string }) {
  return <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
})
