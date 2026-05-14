import axios from 'axios'
import type {
  Resume,
  Job,
  JobCreate,
  JobUpdate,
  MatchRequest,
  MatchResponse,
  RankRequest,
  RankResponse,
  ChatRequest,
  ChatResponse,
  ChatMessage,
  ChatSession,
  ChatHistoryMessage,
  Insight,
  AgentMemory,
  ReflectionData,
  PendingAction,
} from '../types'

const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// Paginated response wrapper from backend
interface PaginatedResponse<T> {
  count: number
  items: T[]
}

export async function uploadResume(file: File): Promise<Resume> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post<Resume>('/resume/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function fetchResumes(): Promise<Resume[]> {
  const { data } = await api.get<PaginatedResponse<Resume>>('/resume/')
  return data.items ?? []
}

export async function fetchResume(id: number): Promise<Resume> {
  const { data } = await api.get<Resume>(`/resume/${id}`)
  return data
}

export async function deleteResume(id: number): Promise<void> {
  await api.delete(`/resume/${id}`)
}

export async function createResumeManual(payload: { filename: string }): Promise<Resume> {
  const { data } = await api.post<Resume>('/resume/manual', payload)
  return data
}

export async function createJob(payload: JobCreate): Promise<Job> {
  const { data } = await api.post<Job>('/jobs/create', payload)
  return data
}

export async function fetchJobs(): Promise<Job[]> {
  const { data } = await api.get<PaginatedResponse<Job>>('/jobs/')
  return data.items ?? []
}

export async function fetchJob(id: number): Promise<Job> {
  const { data } = await api.get<Job>(`/jobs/${id}`)
  return data
}

export async function updateJob(id: number, payload: JobUpdate): Promise<Job> {
  const { data } = await api.put<Job>(`/jobs/${id}`, payload)
  return data
}

export async function deleteJob(id: number): Promise<void> {
  await api.delete(`/jobs/${id}`)
}

export async function matchResumeToJob(payload: MatchRequest): Promise<MatchResponse> {
  const { data } = await api.post<MatchResponse>('/matcher/match', payload)
  return data
}

export async function rankCandidates(payload: RankRequest): Promise<RankResponse> {
  const { data } = await api.post<RankResponse>('/matcher/rank', payload)
  return data
}

export async function sendChatMessage(payload: ChatRequest): Promise<ChatResponse> {
  const { data } = await api.post<ChatResponse>('/query/', {
    message: payload.message,
    session_id: payload.session_id ?? null,
  })
  return data
}

export async function fetchChatSessions(): Promise<ChatSession[]> {
  const { data } = await api.get<ChatSession[]>('/query/sessions')
  return data
}

export async function fetchSessionHistory(sessionId: string): Promise<ChatHistoryMessage[]> {
  const { data } = await api.get<ChatHistoryMessage[]>(`/query/sessions/${sessionId}`)
  return data
}

export async function deleteChatSession(sessionId: string): Promise<void> {
  await api.delete(`/query/sessions/${sessionId}`)
}

export async function fetchInsights(unreadOnly = false): Promise<Insight[]> {
  const { data } = await api.get<Insight[]>('/query/insights', {
    params: { unread_only: unreadOnly },
  })
  return data
}

export async function markInsightRead(insightId: number): Promise<void> {
  await api.post(`/query/insights/${insightId}/read`)
}

export async function fetchMemories(): Promise<AgentMemory[]> {
  const { data } = await api.get<AgentMemory[]>('/query/memories')
  return data
}

export async function deleteMemory(memoryId: number): Promise<void> {
  await api.delete(`/query/memories/${memoryId}`)
}

export interface StreamCallbacks {
  onToken: (text: string) => void
  onStatus: (text: string) => void
  onToolsUsed: (tools: string[]) => void
  onSessionId: (sessionId: string) => void
  onReflection: (data: ReflectionData) => void
  onPendingAction: (data: PendingAction) => void
  onDone: () => void
  onError: (message: string) => void
}

export async function sendChatMessageStream(
  payload: ChatRequest,
  callbacks: StreamCallbacks,
): Promise<void> {
  const response = await fetch('/api/v1/query/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message: payload.message,
      session_id: payload.session_id ?? null,
    }),
  })

  if (!response.ok) {
    callbacks.onError(`Request failed: ${response.status}`)
    return
  }

  const reader = response.body!.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  for (;;) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop()!

    for (const part of parts) {
      let eventType = ''
      let eventData = ''

      for (const line of part.split('\n')) {
        if (line.startsWith('event: ')) eventType = line.slice(7)
        else if (line.startsWith('data: ')) eventData = line.slice(6)
      }

      if (!eventType || !eventData) continue

      try {
        const parsed = JSON.parse(eventData)
        switch (eventType) {
          case 'session': callbacks.onSessionId(parsed.session_id); break
          case 'token': callbacks.onToken(parsed.text); break
          case 'status': callbacks.onStatus(parsed.text); break
          case 'tools_used': callbacks.onToolsUsed(parsed.tools); break
          case 'reflection': callbacks.onReflection(parsed); break
          case 'pending_action': callbacks.onPendingAction(parsed); break
          case 'done': callbacks.onDone(); break
          case 'error': callbacks.onError(parsed.message); break
        }
      } catch { /* skip malformed events */ }
    }
  }
}

export type { ChatMessage }
