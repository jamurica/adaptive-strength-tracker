import { CalendarDays, ChartColumn, ClipboardList, Dumbbell, Flag, LayoutDashboard, LibraryBig, ListChecks, Ruler, Settings2, Weight, X } from 'lucide-react'
import { Suspense, lazy, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { BodyMeasurementsPage } from './body'
import { Administration, ExerciseLibrary } from './catalog'
import { Dashboard } from './dashboard'
import { EquipmentPage } from './equipment'
import { TrainingHistory } from './history'
import { messages } from './messages'
import { links } from './navigation'
import { RecordsPage } from './records'
import { Feedback, PageHeader } from './ui'
import { WorkoutPage } from './workout'

// Chart pages load Recharts on demand, so the main bundle does not grow (DECISIONS 038).
const ProgressPage = lazy(() => import('./progress').then((module) => ({ default: module.ProgressPage })))
const MuscleVolumePage = lazy(() => import('./muscle-volume').then((module) => ({ default: module.MuscleVolumePage })))
// The map carries its own drawing and needs no chart library.
const MuscleMapPage = lazy(() => import('./muscle-map').then((module) => ({ default: module.MuscleMapPage })))
const PeriodComparisonPage = lazy(
  () => import('./period-comparison').then((module) => ({ default: module.PeriodComparisonPage })),
)
// Next-session targets (V0.3) load on demand too; they use no chart library.
const NextSessionPage = lazy(() => import('./next-session').then((module) => ({ default: module.NextSessionPage })))
const ProgressionHistoryPage = lazy(
  () => import('./progression-history').then((module) => ({ default: module.ProgressionHistoryPage })),
)
// The next workout (V0.5a) loads on demand and uses no chart library.
const NextWorkoutPage = lazy(() => import('./next-workout').then((module) => ({ default: module.NextWorkoutPage })))
// Goals (V0.4) load on demand; the goal page brings Recharts with it.
const GoalsPage = lazy(() => import('./goals').then((module) => ({ default: module.GoalsPage })))
const GoalPage = lazy(() => import('./goal').then((module) => ({ default: module.GoalPage })))
// The notebook import (V0.3.1) is used now and then, so it loads on demand.
const NotebookImportPage = lazy(
  () => import('./notebook-import').then((module) => ({ default: module.NotebookImportPage })),
)

const navigation = [
  { href: links.dashboard, label: messages.dashboard, icon: LayoutDashboard },
  { href: links.history, label: messages.history, icon: CalendarDays, section: '#/history/' },
  { href: links.nextWorkout, label: messages.planning.title, icon: ListChecks },
  { href: links.progression, label: messages.progression.title, icon: ClipboardList, section: '#/progression/' },
  { href: links.goals, label: messages.goals.title, icon: Flag, section: '#/goals/' },
  { href: links.library, label: messages.library, icon: LibraryBig },
  { href: links.analyticsVolume, label: messages.analytics.title, icon: ChartColumn, section: '#/analytics/' },
  { href: links.equipment, label: messages.equipment, icon: Weight },
  { href: links.body, label: messages.bodyMeasurements, icon: Ruler },
  { href: links.administration, label: messages.administration, icon: Settings2 },
]

function subscribeToRoute(change: () => void) {
  window.addEventListener('hashchange', change)
  return () => window.removeEventListener('hashchange', change)
}

function currentRoute() {
  return window.location.hash || links.dashboard
}

export function App() {
  const route = useSyncExternalStore(subscribeToRoute, currentRoute)
  const [notice, setNotice] = useState<string | null>(null)
  const main = useRef<HTMLElement>(null)
  const previous = useRef(route)
  useEffect(() => {
    if (previous.current === route) return
    previous.current = route
    window.scrollTo(0, 0)
    main.current?.focus({ preventScroll: true })
  }, [route])
  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(null), 8000)
    return () => window.clearTimeout(timer)
  }, [notice])

  const workoutMatch = /^#\/workouts\/([a-z0-9-]+)$/i.exec(route)
  const recordsMatch = /^#\/exercises\/([a-z0-9-]+)\/records$/i.exec(route)
  const progressMatch = /^#\/exercises\/([a-z0-9-]+)\/progress$/i.exec(route)
  const goalMatch = /^#\/goals\/([a-z0-9-]+)$/i.exec(route)
  let page
  if (route === links.dashboard) page = <Dashboard />
  else if (route === links.history) page = <TrainingHistory notify={setNotice} />
  else if (route === links.notebookImport) page = <NotebookImportPage notify={setNotice} />
  else if (route === links.library) page = <ExerciseLibrary />
  else if (route === links.analyticsVolume) page = <MuscleVolumePage />
  else if (route === links.analyticsMap) page = <MuscleMapPage />
  else if (route === links.analyticsCompare) page = <PeriodComparisonPage />
  else if (route === links.nextWorkout) page = <NextWorkoutPage notify={setNotice} />
  else if (route === links.progression) page = <NextSessionPage notify={setNotice} />
  else if (route === links.progressionHistory) page = <ProgressionHistoryPage />
  else if (route === links.goals) page = <GoalsPage notify={setNotice} />
  else if (goalMatch) page = <GoalPage key={goalMatch[1]} goalId={goalMatch[1]} notify={setNotice} />
  else if (route === links.equipment) page = <EquipmentPage notify={setNotice} />
  else if (route === links.body) page = <BodyMeasurementsPage notify={setNotice} />
  else if (route === links.administration) page = <Administration notify={setNotice} />
  else if (route === links.workoutNew) page = <WorkoutPage key="new" notify={setNotice} />
  else if (workoutMatch) page = <WorkoutPage key={workoutMatch[1]} id={workoutMatch[1]} notify={setNotice} />
  else if (recordsMatch) page = <RecordsPage key={recordsMatch[1]} exerciseId={recordsMatch[1]} />
  else if (progressMatch) page = <ProgressPage key={progressMatch[1]} exerciseId={progressMatch[1]} />
  else page = <PageHeader title={messages.missingPage}><a className="button secondary" href={links.dashboard}>{messages.backToDashboard}</a></PageHeader>

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content" onClick={(event) => {
        event.preventDefault()
        main.current?.focus()
      }}>{messages.skipToContent}</a>
      <aside className="sidebar">
        <a className="brand" href={links.dashboard}>
          <div className="brand-mark"><Dumbbell size={23} strokeWidth={2.25} aria-hidden="true" /></div>
          <span>{messages.application}</span>
        </a>
        <nav className="navigation" aria-label={messages.mainNavigation}>
          {navigation.map(({ href, label, icon: Icon, section }) => (
            <a key={href} href={href} aria-current={route === href || (section && route.startsWith(section)) ? 'page' : undefined}>
              <Icon size={19} aria-hidden="true" /><span>{label}</span>
            </a>
          ))}
        </nav>
      </aside>
      <main id="main-content" ref={main} tabIndex={-1}>
        {notice && <div className="notification">
          <Feedback text={notice} />
          <button type="button" className="icon-button" aria-label={messages.close} onClick={() => setNotice(null)}>
            <X size={18} aria-hidden="true" />
          </button>
        </div>}
        <Suspense fallback={<p className="loading" role="status">{messages.loading}</p>}>{page}</Suspense>
      </main>
    </div>
  )
}

