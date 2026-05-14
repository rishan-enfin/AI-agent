export interface Resume {
  id: number
  filename: string
  skills: string[]
  message?: string
}

export interface ResumeCreate {
  filename: string
}

export interface Job {
  id: number
  title: string
  description: string
  skills: string[]
}

export interface JobCreate {
  title: string
  description: string
  skills: string[]
}

export interface JobUpdate {
  title?: string
  description?: string
  skills?: string[]
}

export interface MatchRequest {
  resume_id: number
  job_id: number
}

export interface MatchResponse {
  resume_id: number
  job_id: number
  match_score: number
  semantic_score: number
  matched_skills: string[]
  missing_skills: string[]
  summary: string
}

export interface RankRequest {
  job_id: number
  resume_ids: number[]
}

export interface RankedCandidate {
  resume_id: number
  filename: string
  score: number
  skill_match: string[]
  missing_skills: string[]
}

export interface RankResponse {
  job_id: number
  job_title: string
  count: number
  ranked_candidates: {
    resume_id: number
    filename: string
    score: number
    matched_skills: string[]
    summary: string
  }[]
}

export interface PendingAction {
  type: 'confirmation' | 'clarification'
  action?: string
  reason?: string
  impact?: string
  question?: string
  options?: string[]
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  toolsUsed?: string[]
  reflection?: ReflectionData | null
  pendingAction?: PendingAction | null
}

export interface Insight {
  id: number
  insight_type: string
  title: string
  content: string
  score: number | null
  resume_id: number | null
  job_id: number | null
  is_read: boolean
  created_at: string
}

export interface AgentMemory {
  id: number
  category: string
  content: string
  relevance_score: number
}

export interface ChatRequest {
  message: string
  session_id?: string | null
}

export interface ReflectionData {
  completeness: number
  accuracy: number
  helpfulness: number
  overall: number
  critique?: string
}

export interface ChatResponse {
  session_id: string
  reply: string
  tools_used: string[]
  reflection?: ReflectionData | null
}

export interface ChatSession {
  session_id: string
  title: string | null
  created_at: string
  updated_at: string
}

export interface ChatHistoryMessage {
  role: string
  content: string | null
  created_at: string
}
