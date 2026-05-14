import { useEffect, useState } from 'react'
import { FileText, Briefcase, Target, TrendingUp, ArrowRight, Bell, CheckCircle2, Sparkles } from 'lucide-react'
import { fetchResumes, fetchJobs, fetchInsights, markInsightRead } from '../services/api'
import type { Resume, Job, Insight } from '../types'
import { Link } from 'react-router-dom'

export default function DashboardPage() {
  const [resumes, setResumes] = useState<Resume[]>([])
  const [jobs, setJobs] = useState<Job[]>([])
  const [insights, setInsights] = useState<Insight[]>([])
  const [loading, setLoading] = useState(true)
  const [showSkeleton, setShowSkeleton] = useState(false)

  useEffect(() => {
    let skeletonTimer: ReturnType<typeof setTimeout> | null = null
    skeletonTimer = setTimeout(() => setShowSkeleton(true), 200)

    Promise.all([fetchResumes(), fetchJobs(), fetchInsights(true)])
      .then(([r, j, ins]) => { setResumes(r); setJobs(j); setInsights(ins) })
      .catch((err) => console.error('dashboard_fetch_error', err))
      .finally(() => { setLoading(false); if (skeletonTimer) clearTimeout(skeletonTimer) })

    return () => { if (skeletonTimer) clearTimeout(skeletonTimer) }
  }, [])

  const handleMarkRead = async (id: number) => {
    await markInsightRead(id)
    setInsights((prev) => prev.filter((i) => i.id !== id))
  }

  if (loading && showSkeleton) return <DashboardSkeleton />
  if (loading) return <div id="dashboard_page" />

  const uniqueSkills = new Set(resumes.flatMap((r) => r.skills)).size

  return (
    <div id="dashboard_page" className="space-y-6 animate-fade-in">
      <div id="dashboard_stats" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard id="dashboard_stat_resumes" label="Total Resumes" value={resumes.length}
          icon={FileText} tint="bg-rose-50" iconBg="bg-gradient-to-br from-rose-400 to-rose-500" />
        <StatCard id="dashboard_stat_jobs" label="Total Jobs" value={jobs.length}
          icon={Briefcase} tint="bg-amber-50" iconBg="bg-gradient-to-br from-amber-400 to-orange-400" />
        <StatCard id="dashboard_stat_matches" label="Possible Matches" value={resumes.length * jobs.length}
          icon={Target} tint="bg-violet-50" iconBg="bg-gradient-to-br from-violet-400 to-purple-500" />
        <StatCard id="dashboard_stat_skills" label="Unique Skills" value={uniqueSkills}
          icon={TrendingUp} tint="bg-teal-50" iconBg="bg-gradient-to-br from-teal-400 to-cyan-400" />
      </div>

      {insights.length > 0 && (
        <div id="dashboard_insights" className="card animate-slide-up">
          <div id="dashboard_insights_header" className="mb-4 flex items-center gap-2">
            <div id="dashboard_insights_icon" className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-50">
              <Bell className="h-4 w-4 text-amber-500" />
            </div>
            <h3 id="dashboard_insights_title" className="text-sm font-semibold text-rm-text">Proactive Insights</h3>
            <span id="dashboard_insights_count" className="ml-auto rounded-full bg-rm-accentMuted px-2.5 py-0.5 text-[11px] font-semibold text-rm-accent">
              {insights.length} new
            </span>
          </div>
          <div id="dashboard_insights_list" className="space-y-2">
            {insights.slice(0, 5).map((insight, i) => (
              <div
                key={insight.id}
                id={`dashboard_insight_${insight.id}`}
                className="group flex items-start gap-3 rounded-xl border border-rm-border bg-white px-4 py-3 transition-all duration-200 hover:shadow-soft animate-slide-up"
                style={{ animationDelay: `${i * 50}ms` }}
              >
                <div id={`dashboard_insight_type_${insight.id}`} className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-amber-50">
                  <Sparkles className="h-3.5 w-3.5 text-amber-500" />
                </div>
                <div id={`dashboard_insight_body_${insight.id}`} className="min-w-0 flex-1">
                  <p id={`dashboard_insight_title_${insight.id}`} className="truncate text-sm font-medium text-rm-text">{insight.title}</p>
                  <p id={`dashboard_insight_content_${insight.id}`} className="mt-0.5 line-clamp-2 text-xs text-rm-textDim">{insight.content}</p>
                </div>
                {insight.score && (
                  <span id={`dashboard_insight_score_${insight.id}`} className="shrink-0 rounded-full bg-rm-successMuted px-2 py-0.5 text-[11px] font-semibold text-rm-success">
                    {insight.score.toFixed(0)}%
                  </span>
                )}
                <button
                  id={`dashboard_insight_dismiss_${insight.id}`}
                  className="shrink-0 rounded-lg p-1 opacity-0 transition-all hover:bg-rm-successMuted group-hover:opacity-100"
                  onClick={() => handleMarkRead(insight.id)}
                >
                  <CheckCircle2 className="h-4 w-4 text-rm-success" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div id="dashboard_lists" className="grid gap-5 lg:grid-cols-2">
        <div id="dashboard_recent_resumes" className="card">
          <div id="dashboard_recent_resumes_header" className="mb-4 flex items-center justify-between">
            <h3 id="dashboard_recent_resumes_title" className="text-sm font-semibold text-rm-text">Recent Resumes</h3>
            <Link id="dashboard_resumes_link" to="/resumes" className="btn-ghost text-xs">
              View All <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          {resumes.length === 0 ? (
            <p id="dashboard_no_resumes" className="text-sm text-rm-textDim">No resumes uploaded yet.</p>
          ) : (
            <div id="dashboard_resume_list" className="space-y-2">
              {resumes.slice(-5).reverse().map((resume, i) => (
                <div
                  key={resume.id}
                  id={`dashboard_resume_${resume.id}`}
                  className="flex items-center justify-between rounded-xl border border-rm-border bg-white px-4 py-3 transition-all duration-200 hover:shadow-soft animate-slide-up"
                  style={{ animationDelay: `${i * 50}ms` }}
                >
                  <div id={`dashboard_resume_info_${resume.id}`} className="flex items-center gap-3">
                    <div id={`dashboard_resume_icon_${resume.id}`} className="flex h-8 w-8 items-center justify-center rounded-lg bg-rose-50">
                      <FileText className="h-4 w-4 text-rose-400" />
                    </div>
                    <span id={`dashboard_resume_name_${resume.id}`} className="text-sm font-medium text-rm-text">{resume.filename}</span>
                  </div>
                  <div id={`dashboard_resume_skills_${resume.id}`} className="hidden gap-1.5 sm:flex">
                    {resume.skills.slice(0, 2).map((skill) => (
                      <span key={skill} id={`dashboard_skill_${resume.id}_${skill}`} className="badge">{skill}</span>
                    ))}
                    {resume.skills.length > 2 && (
                      <span id={`dashboard_skill_more_${resume.id}`} className="badge">+{resume.skills.length - 2}</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div id="dashboard_recent_jobs" className="card">
          <div id="dashboard_recent_jobs_header" className="mb-4 flex items-center justify-between">
            <h3 id="dashboard_recent_jobs_title" className="text-sm font-semibold text-rm-text">Recent Jobs</h3>
            <Link id="dashboard_jobs_link" to="/jobs" className="btn-ghost text-xs">
              View All <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          {jobs.length === 0 ? (
            <p id="dashboard_no_jobs" className="text-sm text-rm-textDim">No jobs created yet.</p>
          ) : (
            <div id="dashboard_job_list" className="space-y-2">
              {jobs.slice(-5).reverse().map((job, i) => (
                <div
                  key={job.id}
                  id={`dashboard_job_${job.id}`}
                  className="flex items-center justify-between rounded-xl border border-rm-border bg-white px-4 py-3 transition-all duration-200 hover:shadow-soft animate-slide-up"
                  style={{ animationDelay: `${i * 50}ms` }}
                >
                  <div id={`dashboard_job_info_${job.id}`} className="flex items-center gap-3">
                    <div id={`dashboard_job_icon_${job.id}`} className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-50">
                      <Briefcase className="h-4 w-4 text-amber-500" />
                    </div>
                    <span id={`dashboard_job_title_${job.id}`} className="text-sm font-medium text-rm-text">{job.title}</span>
                  </div>
                  <div id={`dashboard_job_skills_${job.id}`} className="hidden gap-1.5 sm:flex">
                    {job.skills.slice(0, 2).map((skill) => (
                      <span key={skill} id={`dashboard_job_skill_${job.id}_${skill}`} className="badge-warning">{skill}</span>
                    ))}
                    {job.skills.length > 2 && (
                      <span id={`dashboard_job_skill_more_${job.id}`} className="badge-warning">+{job.skills.length - 2}</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function StatCard({ id, label, value, icon: Icon, tint, iconBg }: {
  id: string; label: string; value: number
  icon: React.ComponentType<{ className?: string }>; tint: string; iconBg: string
}) {
  return (
    <div id={id} className={`rounded-2xl border border-rm-border p-5 transition-all duration-200 hover:shadow-card-hover ${tint}`}>
      <div id={`${id}_inner`} className="flex items-center gap-4">
        <div id={`${id}_icon`} className={`flex h-11 w-11 items-center justify-center rounded-xl ${iconBg} shadow-soft`}>
          <Icon className="h-5 w-5 text-white" />
        </div>
        <div id={`${id}_content`}>
          <p id={`${id}_label`} className="text-xs font-medium text-rm-textMuted">{label}</p>
          <p id={`${id}_value`} className="text-2xl font-bold tracking-tight text-rm-text">{value}</p>
        </div>
      </div>
    </div>
  )
}

function DashboardSkeleton() {
  return (
    <div id="dashboard_skeleton" className="space-y-6">
      <div id="dashboard_skeleton_stats" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} id={`dashboard_skeleton_stat_${i}`} className="rounded-2xl border border-rm-border bg-white p-5">
            <div id={`dashboard_skeleton_stat_inner_${i}`} className="flex items-center gap-4">
              <div id={`dashboard_skeleton_stat_icon_${i}`} className="skeleton h-11 w-11 rounded-xl" />
              <div id={`dashboard_skeleton_stat_text_${i}`} className="space-y-2">
                <div id={`dashboard_skeleton_stat_label_${i}`} className="skeleton h-3 w-20 rounded" />
                <div id={`dashboard_skeleton_stat_value_${i}`} className="skeleton h-7 w-12 rounded" />
              </div>
            </div>
          </div>
        ))}
      </div>
      <div id="dashboard_skeleton_lists" className="grid gap-5 lg:grid-cols-2">
        {[1, 2].map((col) => (
          <div key={col} id={`dashboard_skeleton_list_${col}`} className="card">
            <div id={`dashboard_skeleton_list_title_${col}`} className="skeleton mb-4 h-4 w-32 rounded" />
            <div id={`dashboard_skeleton_list_items_${col}`} className="space-y-2">
              {[1, 2, 3].map((i) => (
                <div key={i} id={`dashboard_skeleton_item_${col}_${i}`} className="skeleton h-14 rounded-xl" />
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
