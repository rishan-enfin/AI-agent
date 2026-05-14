import { useEffect, useState, useCallback } from 'react'
import { Loader2, Sparkles } from 'lucide-react'
import { fetchResumes, fetchJobs, matchResumeToJob } from '../services/api'
import type { Resume, Job, MatchResponse } from '../types'

export default function MatcherPage() {
  const [resumes, setResumes] = useState<Resume[]>([])
  const [jobs, setJobs] = useState<Job[]>([])
  const [selectedResumeId, setSelectedResumeId] = useState<number | ''>('')
  const [selectedJobId, setSelectedJobId] = useState<number | ''>('')
  const [matching, setMatching] = useState(false)
  const [result, setResult] = useState<MatchResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadData = useCallback(() => {
    Promise.all([fetchResumes(), fetchJobs()])
      .then(([r, j]) => { setResumes(r); setJobs(j) })
      .catch((err) => console.error('matcher_load_error', err))
  }, [])

  useEffect(() => { loadData() }, [loadData])

  const handleMatch = async () => {
    if (!selectedResumeId || !selectedJobId) return
    setMatching(true); setError(null); setResult(null)
    try {
      setResult(await matchResumeToJob({ resume_id: Number(selectedResumeId), job_id: Number(selectedJobId) }))
    } catch (err: unknown) { setError(err instanceof Error ? err.message : 'Matching failed') }
    finally { setMatching(false) }
  }

  const selectedResume = resumes.find((r) => r.id === selectedResumeId)
  const selectedJob = jobs.find((j) => j.id === selectedJobId)

  return (
    <div id="matcher_page" className="space-y-6 animate-fade-in">
      <div id="matcher_header">
        <h2 id="matcher_title" className="text-lg font-semibold text-rm-text">Resume-Job Matcher</h2>
        <p id="matcher_subtitle" className="text-xs text-rm-textDim">Compare a resume against a job description</p>
      </div>

      <div id="matcher_selection" className="card">
        <div id="matcher_select_grid" className="grid gap-4 sm:grid-cols-2">
          <div>
            <label id="matcher_resume_label" htmlFor="matcher_resume_select" className="mb-2 block text-xs font-semibold uppercase tracking-wider text-rm-textDim">
              Resume
            </label>
            <select
              id="matcher_resume_select"
              value={selectedResumeId}
              onChange={(e) => { setSelectedResumeId(e.target.value === '' ? '' : Number(e.target.value)); setResult(null) }}
              className="input-field"
            >
              <option value="">Select Resume</option>
              {resumes.map((r) => <option key={r.id} value={r.id}>{r.filename}</option>)}
            </select>
          </div>
          <div>
            <label id="matcher_job_label" htmlFor="matcher_job_select" className="mb-2 block text-xs font-semibold uppercase tracking-wider text-rm-textDim">
              Job
            </label>
            <select
              id="matcher_job_select"
              value={selectedJobId}
              onChange={(e) => { setSelectedJobId(e.target.value === '' ? '' : Number(e.target.value)); setResult(null) }}
              className="input-field"
            >
              <option value="">Select Job</option>
              {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
            </select>
          </div>
        </div>
        <div id="matcher_action" className="mt-4 flex justify-end">
          <button id="matcher_run_btn" className="btn-primary" disabled={!selectedResumeId || !selectedJobId || matching} onClick={handleMatch}>
            {matching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            {matching ? 'Matching...' : 'Run Match'}
          </button>
        </div>
      </div>

      {error && (
        <div id="matcher_error" className="rounded-xl border border-rm-danger/20 bg-rm-dangerMuted px-4 py-3 text-sm text-rm-danger animate-slide-up">
          {error}
        </div>
      )}

      {result && (
        <div id="matcher_result" className="space-y-5 animate-slide-up">
          <div id="matcher_score_card" className="card flex flex-col items-center gap-6 sm:flex-row">
            <ScoreRing id="matcher_score_ring" score={result.match_score} />
            <div id="matcher_score_info">
              <h3 id="matcher_score_title" className="text-base font-semibold text-rm-text">Match Score</h3>
              <p id="matcher_score_pair" className="text-sm text-rm-textDim">
                {selectedResume?.filename} vs {selectedJob?.title}
              </p>
              <span id="matcher_score_summary" className={`mt-2 inline-block rounded-full px-3 py-1 text-xs font-semibold ${
                result.match_score >= 70 ? 'bg-rm-successMuted text-rm-success'
                : result.match_score >= 40 ? 'bg-rm-accentMuted text-rm-accent'
                : 'bg-rm-dangerMuted text-rm-danger'
              }`}>
                {result.summary}
              </span>
            </div>
          </div>

          <div id="matcher_breakdown" className="card space-y-4">
            <h4 id="matcher_breakdown_title" className="text-xs font-semibold uppercase tracking-wider text-rm-textDim">Score Breakdown</h4>
            <ProgressRow id="matcher_bar_skill" label="Skill Match" value={result.match_score} color="bg-rm-primary" />
            <ProgressRow id="matcher_bar_semantic" label="Semantic Similarity" value={result.semantic_score} color="bg-gradient-to-r from-teal-400 to-cyan-400" />
          </div>

          <div id="matcher_skills_grid" className="grid gap-4 sm:grid-cols-2">
            <div id="matcher_matched_skills" className="card">
              <h4 id="matcher_matched_title" className="mb-3 text-xs font-semibold uppercase tracking-wider text-rm-success">Matched Skills</h4>
              <div id="matcher_matched_list" className="flex flex-wrap gap-1.5">
                {result.matched_skills.length === 0
                  ? <span id="matcher_matched_none" className="text-sm text-rm-textDim">None</span>
                  : result.matched_skills.map((skill) => (
                    <span key={skill} id={`matcher_matched_skill_${skill}`} className="badge-success">{skill}</span>
                  ))
                }
              </div>
            </div>
            <div id="matcher_missing_skills" className="card">
              <h4 id="matcher_missing_title" className="mb-3 text-xs font-semibold uppercase tracking-wider text-rm-danger">Missing Skills</h4>
              <div id="matcher_missing_list" className="flex flex-wrap gap-1.5">
                {result.missing_skills.length === 0
                  ? <span id="matcher_missing_none" className="text-sm text-rm-textDim">None</span>
                  : result.missing_skills.map((skill) => (
                    <span key={skill} id={`matcher_missing_skill_${skill}`} className="badge-danger">{skill}</span>
                  ))
                }
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function ScoreRing({ id, score }: { id: string; score: number }) {
  const circumference = 2 * Math.PI * 48
  const offset = circumference - (score / 100) * circumference
  const color = score >= 70 ? '#2ac485' : score >= 40 ? '#f47458' : '#f44336'

  return (
    <div id={id} className="relative h-32 w-32 shrink-0">
      <svg id={`${id}_svg`} className="-rotate-90 h-32 w-32" viewBox="0 0 112 112">
        <circle cx="56" cy="56" r="48" stroke="#f3f4f6" strokeWidth="8" fill="none" />
        <circle
          cx="56" cy="56" r="48"
          stroke={color} strokeWidth="8" fill="none"
          strokeDasharray={circumference} strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-1000 ease-out"
        />
      </svg>
      <div id={`${id}_label`} className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-bold text-rm-text">{score}%</span>
      </div>
    </div>
  )
}

function ProgressRow({ id, label, value, color }: { id: string; label: string; value: number; color: string }) {
  return (
    <div id={id}>
      <div id={`${id}_header`} className="mb-1.5 flex justify-between text-xs">
        <span id={`${id}_label`} className="font-medium text-rm-textMuted">{label}</span>
        <span id={`${id}_value`} className="font-semibold text-rm-text">{value}%</span>
      </div>
      <div id={`${id}_track`} className="progress-bar">
        <div id={`${id}_fill`} className={`progress-bar-fill ${color}`} style={{ width: `${value}%` }} />
      </div>
    </div>
  )
}
