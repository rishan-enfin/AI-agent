import { Outlet, NavLink, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  FileText,
  Briefcase,
  Target,
  ListOrdered,
  MessageSquare,
  Menu,
  X,
  Search,
  Bot,
} from 'lucide-react'
import { useState } from 'react'

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/resumes', label: 'Resumes', icon: FileText },
  { to: '/jobs', label: 'Jobs', icon: Briefcase },
  { to: '/matcher', label: 'Matcher', icon: Target },
  { to: '/ranking', label: 'Ranking', icon: ListOrdered },
  { to: '/chat', label: 'AI Agent', icon: MessageSquare },
]

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()

  return (
    <div id="layout_root" className="flex h-screen bg-rm-bg">
      {sidebarOpen && (
        <div
          id="layout_mobile_overlay"
          className="fixed inset-0 z-40 bg-black/15 backdrop-blur-sm lg:hidden animate-fade-in"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        id="layout_sidebar"
        className={`fixed inset-y-0 left-0 z-50 w-60 transform border-r border-rm-border bg-white transition-transform duration-300 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div id="layout_sidebar_header" className="border-b border-rm-border px-5 py-5">
          <div id="layout_sidebar_profile" className="flex items-center gap-3">
            <div id="layout_avatar" className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-purple-600">
              <Bot className="h-4 w-4 text-white" />
            </div>
            <div id="layout_profile_text" className="min-w-0 flex-1">
              <h1 id="layout_logo" className="truncate text-sm font-semibold text-rm-text">Resume Matcher</h1>
              <span id="layout_logo_badge" className="text-[11px] font-medium text-rm-primary">AI Agent</span>
            </div>
            <button
              id="layout_sidebar_close"
              className="ml-auto lg:hidden"
              onClick={() => setSidebarOpen(false)}
              aria-label="Close sidebar"
            >
              <X className="h-4 w-4 text-rm-textDim" />
            </button>
          </div>
          <div id="layout_search" className="mt-4 flex items-center gap-2 rounded-xl bg-rm-bgAlt px-3 py-2">
            <Search className="h-3.5 w-3.5 text-rm-textDim" />
            <span id="layout_search_text" className="text-xs text-rm-textDim">Search...</span>
          </div>
        </div>

        <nav id="layout_nav" className="flex flex-col gap-0.5 p-3">
          <span id="layout_nav_section" className="mb-1 px-3 text-[10px] font-semibold uppercase tracking-widest text-rm-textDim">General</span>
          {navItems.map((item) => {
            const isActive = location.pathname === item.to
            return (
              <NavLink
                key={item.to}
                to={item.to}
                id={`layout_nav_${item.to.replace('/', '') || 'dashboard'}`}
                className={`flex items-center gap-3 rounded-xl px-3 py-2 text-[13px] font-medium transition-all duration-200 ${
                  isActive
                    ? 'bg-rm-bgAlt text-rm-text'
                    : 'text-rm-textMuted hover:bg-rm-bgAlt hover:text-rm-text'
                }`}
                onClick={() => setSidebarOpen(false)}
              >
                <item.icon className={`h-4 w-4 ${isActive ? 'text-rm-primary' : 'text-rm-textDim'}`} />
                {item.label}
              </NavLink>
            )
          })}
        </nav>
      </aside>

      <div id="layout_main" className="flex flex-1 flex-col overflow-hidden">
        <header id="layout_topbar" className="flex items-center gap-4 border-b border-rm-border bg-white px-6 py-3">
          <button
            id="layout_menu_toggle"
            className="btn-ghost lg:hidden"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <h2 id="layout_page_title" className="text-sm font-semibold text-rm-text">
            {navItems.find((n) => n.to === location.pathname)?.label ?? 'Resume Matcher'}
          </h2>
          <div id="layout_topbar_spacer" className="flex-1" />
          <div id="layout_topbar_status" className="flex items-center gap-2 rounded-full bg-rm-successMuted px-3 py-1">
            <div id="layout_topbar_dot" className="h-1.5 w-1.5 rounded-full bg-rm-success animate-pulse-soft" />
            <span id="layout_topbar_status_text" className="text-[11px] font-medium text-rm-success">Online</span>
          </div>
        </header>

        <main id="layout_content" className="flex-1 overflow-y-auto bg-rm-bgAlt p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
