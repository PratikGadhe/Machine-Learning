import { NavLink, Outlet, useLocation } from 'react-router'

import ErrorBoundary from './ErrorBoundary.jsx'

const PAGES = [
  ['/', 'Dashboard'],
  ['/predict', 'Predict'],
  ['/compare', 'Model comparison'],
  ['/history', 'History'],
  ['/model', 'Model information'],
]

export default function Layout() {
  const { pathname } = useLocation()
  return (
    <div className="min-h-screen md:flex">
      <header className="border-b border-slate-200 bg-white md:w-56 md:shrink-0 md:border-r md:border-b-0">
        <div className="md:sticky md:top-0">
          <div className="px-4 py-4">
            <p className="text-lg font-semibold">WattWise</p>
            <p className="text-xs text-slate-500">Appliance energy forecasting</p>
          </div>
          <nav aria-label="Main" className="flex flex-wrap gap-1 px-2 pb-2 md:flex-col md:flex-nowrap">
            {PAGES.map(([to, label]) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `rounded-md px-3 py-2 text-sm whitespace-nowrap ${
                    isActive
                      ? 'bg-blue-50 font-medium text-blue-800'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main className="min-w-0 flex-1 p-4 md:p-8">
        <div className="mx-auto max-w-5xl space-y-6">
          {/* Keyed by path, so moving to another page clears a failure. */}
          <ErrorBoundary key={pathname}>
            <Outlet />
          </ErrorBoundary>
        </div>
      </main>
    </div>
  )
}
