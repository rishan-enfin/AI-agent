import { useEffect, useState, useCallback } from 'react'
import { Plus, Trash2, Edit2, X, Briefcase } from 'lucide-react'
import { fetchJobs, createJob, updateJob, deleteJob } from '../services/api'
import type { Job, JobCreate, JobUpdate } from '../types'

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([])
  const [loading, setLoading] = useState(true)
  const [showSkeleton, setShowSkeleton] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [editingJob, setEditingJob] = useState<Job | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const loadJobs = useCallback(() => {
    let skeletonTimer: ReturnType<typeof setTimeout> | null = null
    skeletonTimer = setTimeout(() => setShowSkeleton(true), 200)
    fetchJobs()
      .then(setJobs)
      .catch((err) => console.error('jobs_fetch_error', err))
      .finally(() => { setLoading(false); if (skeletonTimer) clearTimeout(skeletonTimer) })
    return () => { if (skeletonTimer) clearTimeout(skeletonTimer) }
  }, [])

  useEffect(() => { const cleanup = loadJobs(); return cleanup }, [loadJobs])

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault(); setSubmitting(true); setError(null)
    const form = e.currentTarget; const formData = new FormData(form)
    const skills = (formData.get('skills') as string).split(',').map((s) => s.trim()).filter(Boolean)
    const jobData: JobCreate = { title: formData.get('title') as string, description: formData.get('description') as string, skills }
    try {
      if (editingJob) {
        const payload: JobUpdate = {}
        if (formData.get('title')) payload.title = formData.get('title') as string
        if (formData.get('description')) payload.description = formData.get('description') as string
        if (formData.get('skills')) payload.skills = skills
        await updateJob(editingJob.id, payload as JobCreate)
      } else { await createJob(jobData) }
      closeForm(); loadJobs()
    } catch (err: unknown) { setError(err instanceof Error ? err.message : 'Operation failed') }
    finally { setSubmitting(false) }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this job posting?')) return
    try { await deleteJob(id); loadJobs() } catch (err) { console.error('job_delete_error', err) }
  }

  const openEdit = (job: Job) => { setEditingJob(job); setShowForm(true) }
  const closeForm = () => { setShowForm(false); setEditingJob(null); setError(null) }

  if (loading && showSkeleton) return <JobsSkeleton />
  if (loading) return <div id="jobs_page" />

  return (
    <div id="jobs_page" className="space-y-6 animate-fade-in">
      <div id="jobs_header" className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 id="jobs_title" className="text-lg font-semibold text-rm-text">Jobs</h2>
          <p id="jobs_subtitle" className="text-xs text-rm-textDim">Manage job postings and requirements</p>
        </div>
        <button id="jobs_create_btn" className="btn-primary" onClick={() => setShowForm(true)}>
          <Plus className="h-4 w-4" /> Create Job
        </button>
      </div>

      {error && (
        <div id="jobs_error" className="rounded-xl border border-rm-danger/20 bg-rm-dangerMuted px-4 py-3 text-sm text-rm-danger animate-slide-up">
          {error}
        </div>
      )}

      {jobs.length === 0 ? (
        <div id="jobs_empty" className="card py-16 text-center">
          <div id="jobs_empty_icon_wrap" className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-50">
            <Briefcase id="jobs_empty_icon" className="h-7 w-7 text-amber-500" />
          </div>
          <h3 id="jobs_empty_title" className="text-base font-semibold text-rm-text">No jobs yet</h3>
          <p id="jobs_empty_desc" className="mt-1 text-sm text-rm-textDim">Create a job posting to start matching candidates.</p>
        </div>
      ) : (
        <div id="jobs_list" className="space-y-3">
          {jobs.map((job, i) => (
            <div
              key={job.id}
              id={`job_card_${job.id}`}
              className="card group animate-slide-up"
              style={{ animationDelay: `${i * 40}ms` }}
            >
              <div id={`job_card_header_${job.id}`} className="flex items-start justify-between">
                <div id={`job_card_info_${job.id}`} className="flex items-center gap-3">
                  <div id={`job_card_icon_${job.id}`} className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-50">
                    <Briefcase className="h-5 w-5 text-amber-500" />
                  </div>
                  <h3 id={`job_card_title_${job.id}`} className="text-sm font-semibold text-rm-text">{job.title}</h3>
                </div>
                <div id={`job_card_actions_${job.id}`} className="flex gap-1 opacity-0 transition-opacity group-hover:opacity-100">
                  <button id={`job_edit_btn_${job.id}`} className="btn-ghost" onClick={() => openEdit(job)} aria-label="Edit job">
                    <Edit2 className="h-4 w-4" />
                  </button>
                  <button id={`job_delete_btn_${job.id}`} className="rounded-xl p-2 text-rm-textDim transition-colors hover:bg-rm-dangerMuted hover:text-rm-danger" onClick={() => handleDelete(job.id)} aria-label="Delete job">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
              <div id={`job_card_skills_${job.id}`} className="mt-3 flex flex-wrap gap-1.5">
                {job.skills.map((skill) => (
                  <span key={skill} id={`job_skill_${job.id}_${skill}`} className="badge-warning">{skill}</span>
                ))}
              </div>
              <p id={`job_card_desc_${job.id}`} className="mt-3 line-clamp-2 text-sm leading-relaxed text-rm-textDim">{job.description}</p>
            </div>
          ))}
        </div>
      )}

      {showForm && (
        <div id="job_form_modal" className="modal-overlay" onClick={closeForm}>
          <div id="job_form_panel" className="modal-panel max-w-2xl" onClick={(e) => e.stopPropagation()}>
            <div id="job_form_header" className="mb-5 flex items-center justify-between">
              <h3 id="job_form_title" className="text-lg font-semibold text-rm-text">
                {editingJob ? 'Edit Job' : 'Create Job'}
              </h3>
              <button id="job_form_close" onClick={closeForm} className="btn-ghost" aria-label="Close form">
                <X className="h-5 w-5" />
              </button>
            </div>
            <form id="job_form" onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label id="job_form_title_label" htmlFor="job_title" className="mb-2 block text-sm font-medium text-rm-textMuted">Title</label>
                <input id="job_title" name="title" type="text" required defaultValue={editingJob?.title ?? ''} placeholder="Senior Frontend Developer" className="input-field" />
              </div>
              <div>
                <label id="job_form_desc_label" htmlFor="job_description" className="mb-2 block text-sm font-medium text-rm-textMuted">Description</label>
                <textarea id="job_description" name="description" rows={4} required defaultValue={editingJob?.description ?? ''} placeholder="We are looking for..." className="input-field" />
              </div>
              <div>
                <label id="job_form_skills_label" htmlFor="job_skills" className="mb-2 block text-sm font-medium text-rm-textMuted">Required Skills (comma-separated)</label>
                <input id="job_skills" name="skills" type="text" required defaultValue={editingJob?.skills.join(', ') ?? ''} placeholder="React, TypeScript, Node.js" className="input-field" />
              </div>
              <div id="job_form_actions" className="flex justify-end gap-2 pt-2">
                <button id="job_form_cancel" type="button" className="btn-secondary" onClick={closeForm}>Cancel</button>
                <button id="job_form_submit" type="submit" className="btn-primary" disabled={submitting}>
                  {submitting ? 'Saving...' : editingJob ? 'Update' : 'Create'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

function JobsSkeleton() {
  return (
    <div id="jobs_skeleton" className="space-y-6">
      <div id="jobs_skeleton_header" className="flex justify-between">
        <div id="jobs_skeleton_title" className="space-y-2">
          <div id="jobs_skeleton_title_bar" className="skeleton h-5 w-24 rounded-lg" />
          <div id="jobs_skeleton_subtitle_bar" className="skeleton h-3 w-48 rounded" />
        </div>
        <div id="jobs_skeleton_btn" className="skeleton h-10 w-28 rounded-xl" />
      </div>
      <div id="jobs_skeleton_list" className="space-y-3">
        {[1, 2, 3].map((i) => (
          <div key={i} id={`jobs_skeleton_card_${i}`} className="card">
            <div id={`jobs_skeleton_card_title_${i}`} className="skeleton mb-3 h-5 w-48 rounded" />
            <div id={`jobs_skeleton_card_badges_${i}`} className="mb-3 flex gap-2">
              {[1, 2, 3, 4].map((j) => (
                <div key={j} id={`jobs_skeleton_badge_${i}_${j}`} className="skeleton h-5 w-16 rounded-full" />
              ))}
            </div>
            <div id={`jobs_skeleton_card_desc_${i}`} className="skeleton h-4 w-full rounded" />
          </div>
        ))}
      </div>
    </div>
  )
}
