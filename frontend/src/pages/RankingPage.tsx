import { useEffect, useState, useCallback } from 'react'
import { ListOrdered, Loader2, Download, Eye, X } from 'lucide-react'
import jsPDF from 'jspdf'
import { fetchResumes, fetchJobs, rankCandidates } from '../services/api'
import type { Resume, Job, RankResponse } from '../types'

export default function RankingPage() {
  const [resumes, setResumes] = useState<Resume[]>([])
  const [jobs, setJobs] = useState<Job[]>([])
  const [selectedJobId, setSelectedJobId] = useState<number | ''>('')
  const [selectedResumeIds, setSelectedResumeIds] = useState<number[]>([])
  const [result, setResult] = useState<RankResponse | null>(null)
  const [ranking, setRanking] = useState(false)
  const [preview, setPreview] = useState<Resume | null>(null)

  const loadData = useCallback(() => {
    Promise.all([fetchResumes(), fetchJobs()]).then(([r, j]) => { setResumes(r); setJobs(j) })
  }, [])

  useEffect(() => { loadData() }, [loadData])

  const toggleResume = (id: number) => {
    setSelectedResumeIds((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id])
    setResult(null)
  }

  const handleRank = async () => {
    if (!selectedJobId || selectedResumeIds.length < 2) return
    setRanking(true)
    try { setResult(await rankCandidates({ job_id: Number(selectedJobId), resume_ids: selectedResumeIds })) }
    finally { setRanking(false) }
  }

  const exportPDF = () => {
    if (!result) return
    const doc = new jsPDF()
    doc.text(`Ranking Report - ${result.job_title}`, 10, 10)
    result.ranked_candidates.forEach((c, i) => { doc.text(`${i + 1}. ${c.filename} - ${c.score}%`, 10, 20 + i * 10) })
    doc.save('ranking.pdf')
  }

  const scoreColor = (score: number) =>
    score >= 70 ? 'text-rm-success' : score >= 40 ? 'text-rm-accent' : 'text-rm-danger'

  const scoreBg = (score: number) =>
    score >= 70 ? 'bg-rm-successMuted' : score >= 40 ? 'bg-rm-accentMuted' : 'bg-rm-dangerMuted'

  return (
    <div id="ranking_page" className="space-y-6 animate-fade-in">
      <div id="ranking_header">
        <h2 id="ranking_title" className="text-lg font-semibold text-rm-text">Candidate Ranking</h2>
        <p id="ranking_subtitle" className="text-xs text-rm-textDim">Rank multiple candidates against a job position</p>
      </div>

      <div id="ranking_selection" className="card space-y-4">
        <div>
          <label id="ranking_job_label" htmlFor="ranking_job_select" className="mb-2 block text-xs font-semibold uppercase tracking-wider text-rm-textDim">
            Job Position
          </label>
          <select id="ranking_job_select" value={selectedJobId} onChange={(e) => setSelectedJobId(Number(e.target.value))} className="input-field">
            <option value="">Select Job</option>
            {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
          </select>
        </div>

        <div>
          <label id="ranking_candidates_label" className="mb-2 block text-xs font-semibold uppercase tracking-wider text-rm-textDim">
            Candidates ({selectedResumeIds.length} selected)
          </label>
          <div id="ranking_candidates_list" className="max-h-52 space-y-1 overflow-y-auto rounded-xl border border-rm-border bg-rm-bgAlt p-3">
            {resumes.map((r) => (
              <label key={r.id} id={`ranking_candidate_${r.id}`} className="flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2 transition-colors hover:bg-white">
                <input
                  id={`ranking_checkbox_${r.id}`}
                  type="checkbox"
                  checked={selectedResumeIds.includes(r.id)}
                  onChange={() => toggleResume(r.id)}
                  className="h-4 w-4 rounded border-rm-border accent-rm-primary"
                />
                <span id={`ranking_candidate_name_${r.id}`} className="flex-1 text-sm text-rm-text">{r.filename}</span>
                <button id={`ranking_preview_btn_${r.id}`} onClick={(e) => { e.preventDefault(); setPreview(r) }} className="btn-ghost text-xs">
                  <Eye className="h-3 w-3" /> Preview
                </button>
              </label>
            ))}
          </div>
        </div>

        <button id="ranking_run_btn" className="btn-primary w-full" onClick={handleRank} disabled={!selectedJobId || selectedResumeIds.length < 2 || ranking}>
          {ranking ? <Loader2 className="h-4 w-4 animate-spin" /> : <ListOrdered className="h-4 w-4" />}
          {ranking ? 'Ranking...' : 'Rank Candidates'}
        </button>
      </div>

      {result && (
        <div id="ranking_results" className="space-y-5 animate-slide-up">
          <div id="ranking_podium" className="grid gap-4 sm:grid-cols-3">
            {result.ranked_candidates.slice(0, 3).map((c, i) => (
              <div key={c.resume_id} id={`ranking_top_${i + 1}`} className={`card text-center ${i === 0 ? 'sm:order-2 ring-1 ring-rm-accent/20' : i === 1 ? 'sm:order-1' : 'sm:order-3'}`}>
                <MedalIcon id={`ranking_medal_${i + 1}`} rank={i + 1} />
                <h3 id={`ranking_top_name_${i + 1}`} className="mt-2 text-sm font-semibold text-rm-text">{c.filename}</h3>
                <p id={`ranking_top_score_${i + 1}`} className={`text-2xl font-bold ${scoreColor(c.score)}`}>{c.score}%</p>
                <span id={`ranking_top_summary_${i + 1}`} className={`mt-1 inline-block rounded-full px-2 py-0.5 text-[10px] font-semibold ${scoreBg(c.score)} ${scoreColor(c.score)}`}>
                  {c.summary}
                </span>
              </div>
            ))}
          </div>

          {result.ranked_candidates.length >= 2 && (
            <div id="ranking_comparison" className="card">
              <h3 id="ranking_comparison_title" className="mb-4 text-xs font-semibold uppercase tracking-wider text-rm-textDim">Top 2 Comparison</h3>
              <div id="ranking_comparison_grid" className="grid gap-6 sm:grid-cols-2">
                {result.ranked_candidates.slice(0, 2).map((c) => (
                  <div key={c.resume_id} id={`ranking_compare_${c.resume_id}`}>
                    <h4 id={`ranking_compare_name_${c.resume_id}`} className="font-semibold text-rm-text">{c.filename}</h4>
                    <p id={`ranking_compare_score_${c.resume_id}`} className={`text-sm ${scoreColor(c.score)}`}>Score: {c.score}%</p>
                    <div id={`ranking_compare_skills_${c.resume_id}`} className="mt-2 flex flex-wrap gap-1">
                      {c.matched_skills.map((s) => <span key={s} className="badge-success">{s}</span>)}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div id="ranking_full_list" className="space-y-2">
            <h3 id="ranking_full_list_title" className="text-xs font-semibold uppercase tracking-wider text-rm-textDim">Full Ranking</h3>
            {result.ranked_candidates.map((c, i) => (
              <div key={c.resume_id} id={`ranking_row_${c.resume_id}`} className="card flex items-center justify-between py-3">
                <div id={`ranking_row_info_${c.resume_id}`} className="flex items-center gap-3">
                  <span id={`ranking_row_rank_${c.resume_id}`} className="flex h-7 w-7 items-center justify-center rounded-lg bg-rm-primaryMuted text-xs font-bold text-rm-primary">{i + 1}</span>
                  <span id={`ranking_row_name_${c.resume_id}`} className="text-sm font-medium text-rm-text">{c.filename}</span>
                </div>
                <span id={`ranking_row_score_${c.resume_id}`} className={`text-sm font-bold ${scoreColor(c.score)}`}>{c.score}%</span>
              </div>
            ))}
          </div>

          <button id="ranking_export_btn" className="btn-secondary" onClick={exportPDF}>
            <Download className="h-4 w-4" /> Export PDF
          </button>
        </div>
      )}

      {preview && (
        <div id="ranking_preview_modal" className="modal-overlay" onClick={() => setPreview(null)}>
          <div id="ranking_preview_panel" className="modal-panel max-w-2xl" onClick={(e) => e.stopPropagation()}>
            <div id="ranking_preview_header" className="mb-4 flex items-center justify-between">
              <h3 id="ranking_preview_title" className="text-lg font-semibold text-rm-text">{preview.filename}</h3>
              <button id="ranking_preview_close" onClick={() => setPreview(null)} className="btn-ghost" aria-label="Close preview">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div id="ranking_preview_skills" className="mb-4 flex flex-wrap gap-1.5">
              {preview.skills.map((s) => <span key={s} className="badge">{s}</span>)}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function MedalIcon({ id, rank }: { id: string; rank: number }) {
  const colors = {
    1: { outer: '#f59e0b', inner: '#fbbf24', text: '#92400e' },
    2: { outer: '#94a3b8', inner: '#cbd5e1', text: '#475569' },
    3: { outer: '#cd7c2f', inner: '#e4a853', text: '#78350f' },
  }
  const c = colors[rank as 1 | 2 | 3] ?? colors[3]

  return (
    <svg id={id} width="48" height="48" viewBox="0 0 48 48" fill="none" className="mx-auto">
      <circle cx="24" cy="24" r="20" fill={c.outer} opacity="0.15" />
      <circle cx="24" cy="24" r="14" fill={c.outer} />
      <circle cx="24" cy="24" r="10" fill={c.inner} />
      <text x="24" y="28" textAnchor="middle" fill={c.text} fontSize="14" fontWeight="bold">{rank}</text>
    </svg>
  )
}
