import { useEffect, useState, useCallback } from 'react'
import { Upload, Trash2, Eye, X, Plus } from 'lucide-react'
import { fetchResumes, deleteResume, uploadResume, createResumeManual } from '../services/api'
import type { Resume } from '../types'

export default function ResumesPage() {
  const [resumes, setResumes] = useState<Resume[]>([])
  const [loading, setLoading] = useState(true)
  const [showSkeleton, setShowSkeleton] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [showUploadModal, setShowUploadModal] = useState(false)
  const [showManualModal, setShowManualModal] = useState(false)
  const [selectedResume, setSelectedResume] = useState<Resume | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadResumes = useCallback(() => {
    let skeletonTimer: ReturnType<typeof setTimeout> | null = null
    skeletonTimer = setTimeout(() => setShowSkeleton(true), 200)
    fetchResumes()
      .then(setResumes)
      .catch((err) => console.error('resume_fetch_error', err))
      .finally(() => { setLoading(false); if (skeletonTimer) clearTimeout(skeletonTimer) })
    return () => { if (skeletonTimer) clearTimeout(skeletonTimer) }
  }, [])

  useEffect(() => { const cleanup = loadResumes(); return cleanup }, [loadResumes])

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true); setError(null)
    try { await uploadResume(file); setShowUploadModal(false); loadResumes() }
    catch (err: unknown) { setError(err instanceof Error ? err.message : 'Upload failed') }
    finally { setUploading(false) }
  }

  const handleManualCreate = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault(); setUploading(true); setError(null)
    const form = e.currentTarget; const formData = new FormData(form)
    try { await createResumeManual({ filename: formData.get('filename') as string }); setShowManualModal(false); form.reset(); loadResumes() }
    catch (err: unknown) { setError(err instanceof Error ? err.message : 'Creation failed') }
    finally { setUploading(false) }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this resume?')) return
    try { await deleteResume(id); loadResumes() }
    catch (err) { console.error('resume_delete_error', err) }
  }

  if (loading && showSkeleton) return <ResumesSkeleton />
  if (loading) return <div id="resumes_page" />

  return (
    <div id="resumes_page" className="space-y-6 animate-fade-in">
      <div id="resumes_header" className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 id="resumes_title" className="text-lg font-semibold text-rm-text">Resumes</h2>
          <p id="resumes_subtitle" className="text-xs text-rm-textDim">Upload and manage candidate resumes</p>
        </div>
        <div id="resumes_actions" className="flex gap-2">
          <button id="resumes_upload_btn" className="btn-primary" onClick={() => setShowUploadModal(true)}>
            <Upload className="h-4 w-4" /> Upload
          </button>
          <button id="resumes_manual_btn" className="btn-secondary" onClick={() => setShowManualModal(true)}>
            <Plus className="h-4 w-4" /> Manual
          </button>
        </div>
      </div>

      {error && (
        <div id="resumes_error" className="rounded-xl border border-rm-danger/20 bg-rm-dangerMuted px-4 py-3 text-sm text-rm-danger animate-slide-up">
          {error}
        </div>
      )}

      {resumes.length === 0 ? (
        <div id="resumes_empty" className="card py-16 text-center">
          <div id="resumes_empty_icon_wrap" className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-rose-50">
            <Upload id="resumes_empty_icon" className="h-7 w-7 text-rose-400" />
          </div>
          <h3 id="resumes_empty_title" className="text-base font-semibold text-rm-text">No resumes yet</h3>
          <p id="resumes_empty_desc" className="mt-1 text-sm text-rm-textDim">Upload a PDF/DOCX or add one manually to get started.</p>
        </div>
      ) : (
        <div id="resumes_grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {resumes.map((resume, i) => (
            <div
              key={resume.id}
              id={`resume_card_${resume.id}`}
              className="card group flex flex-col gap-3 animate-slide-up"
              style={{ animationDelay: `${i * 40}ms` }}
            >
              <div id={`resume_card_header_${resume.id}`} className="flex items-start justify-between">
                <div id={`resume_card_name_wrap_${resume.id}`} className="flex items-center gap-2">
                  <div id={`resume_card_icon_${resume.id}`} className="flex h-8 w-8 items-center justify-center rounded-lg bg-rose-50">
                    <Eye className="h-4 w-4 text-rose-400" />
                  </div>
                  <h3 id={`resume_card_name_${resume.id}`} className="text-sm font-semibold text-rm-text">{resume.filename}</h3>
                </div>
                <button
                  id={`resume_delete_btn_${resume.id}`}
                  className="rounded-lg p-1.5 text-rm-textDim opacity-0 transition-all hover:bg-rm-dangerMuted hover:text-rm-danger group-hover:opacity-100"
                  onClick={() => handleDelete(resume.id)}
                  aria-label="Delete resume"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <div id={`resume_card_skills_${resume.id}`} className="flex flex-wrap gap-1.5">
                {resume.skills.slice(0, 5).map((skill) => (
                  <span key={skill} id={`resume_skill_${resume.id}_${skill}`} className="badge">{skill}</span>
                ))}
                {resume.skills.length > 5 && (
                  <span id={`resume_skill_more_${resume.id}`} className="badge">+{resume.skills.length - 5}</span>
                )}
              </div>
              <button
                id={`resume_view_btn_${resume.id}`}
                className="btn-ghost mt-auto w-full justify-center text-xs"
                onClick={() => setSelectedResume(resume)}
              >
                <Eye className="h-3.5 w-3.5" /> View Details
              </button>
            </div>
          ))}
        </div>
      )}

      {showUploadModal && (
        <div id="resume_upload_modal" className="modal-overlay" onClick={() => setShowUploadModal(false)}>
          <div id="resume_upload_modal_panel" className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <ModalHeader id="resume_upload_modal" title="Upload Resume" onClose={() => setShowUploadModal(false)} />
            <form id="resume_upload_form" className="space-y-4">
              <div>
                <label id="resume_upload_label" htmlFor="resume_file_input" className="mb-2 block text-sm font-medium text-rm-textMuted">
                  Select PDF or DOCX file
                </label>
                <input id="resume_file_input" type="file" accept=".pdf,.docx" onChange={handleFileUpload} className="input-field" disabled={uploading} />
              </div>
              {uploading && <p id="resume_upload_loading" className="text-sm text-rm-primary animate-pulse-soft">Uploading and parsing...</p>}
            </form>
          </div>
        </div>
      )}

      {showManualModal && (
        <div id="resume_manual_modal" className="modal-overlay" onClick={() => setShowManualModal(false)}>
          <div id="resume_manual_modal_panel" className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <ModalHeader id="resume_manual_modal" title="Add Resume Manually" onClose={() => setShowManualModal(false)} />
            <form id="resume_manual_form" onSubmit={handleManualCreate} className="space-y-4">
              <div>
                <label id="resume_manual_filename_label" htmlFor="resume_manual_filename" className="mb-2 block text-sm font-medium text-rm-textMuted">Filename</label>
                <input id="resume_manual_filename" name="filename" type="text" required placeholder="john_doe_resume.pdf" className="input-field" />
              </div>
              <div id="resume_manual_actions" className="flex justify-end gap-2 pt-2">
                <button id="resume_manual_cancel" type="button" className="btn-secondary" onClick={() => setShowManualModal(false)}>Cancel</button>
                <button id="resume_manual_submit" type="submit" className="btn-primary" disabled={uploading}>{uploading ? 'Creating...' : 'Create'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {selectedResume && (
        <div id="resume_detail_modal" className="modal-overlay" onClick={() => setSelectedResume(null)}>
          <div id="resume_detail_modal_panel" className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <ModalHeader id="resume_detail_modal" title="Resume Details" onClose={() => setSelectedResume(null)} />
            <div id="resume_detail_content" className="space-y-4">
              <h4 id="resume_detail_filename" className="text-lg font-semibold text-rm-text">{selectedResume.filename}</h4>
              <div>
                <h5 id="resume_detail_skills_title" className="mb-2 text-xs font-semibold uppercase tracking-wider text-rm-textDim">Skills</h5>
                <div id="resume_detail_skills" className="flex flex-wrap gap-1.5">
                  {selectedResume.skills.map((skill) => (
                    <span key={skill} id={`resume_detail_skill_${skill}`} className="badge">{skill}</span>
                  ))}
                </div>
              </div>
              {selectedResume.message && (
                <div>
                  <h5 id="resume_detail_msg_title" className="mb-2 text-xs font-semibold uppercase tracking-wider text-rm-textDim">Message</h5>
                  <p id="resume_detail_msg" className="text-sm text-rm-text">{selectedResume.message}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function ModalHeader({ id, title, onClose }: { id: string; title: string; onClose: () => void }) {
  return (
    <div id={`${id}_header`} className="mb-5 flex items-center justify-between">
      <h3 id={`${id}_title`} className="text-lg font-semibold text-rm-text">{title}</h3>
      <button id={`${id}_close`} onClick={onClose} className="btn-ghost" aria-label="Close modal">
        <X className="h-5 w-5" />
      </button>
    </div>
  )
}

function ResumesSkeleton() {
  return (
    <div id="resumes_skeleton" className="space-y-6">
      <div id="resumes_skeleton_header" className="flex justify-between">
        <div id="resumes_skeleton_title" className="space-y-2">
          <div id="resumes_skeleton_title_bar" className="skeleton h-5 w-32 rounded-lg" />
          <div id="resumes_skeleton_subtitle_bar" className="skeleton h-3 w-48 rounded" />
        </div>
        <div id="resumes_skeleton_btn" className="skeleton h-10 w-28 rounded-xl" />
      </div>
      <div id="resumes_skeleton_grid" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {[1, 2, 3].map((i) => (
          <div key={i} id={`resumes_skeleton_card_${i}`} className="card">
            <div id={`resumes_skeleton_card_name_${i}`} className="skeleton mb-3 h-4 w-3/4 rounded" />
            <div id={`resumes_skeleton_card_badges_${i}`} className="mb-3 flex gap-2">
              {[1, 2, 3].map((j) => (
                <div key={j} id={`resumes_skeleton_badge_${i}_${j}`} className="skeleton h-5 w-16 rounded-full" />
              ))}
            </div>
            <div id={`resumes_skeleton_card_btn_${i}`} className="skeleton h-9 w-full rounded-xl" />
          </div>
        ))}
      </div>
    </div>
  )
}
