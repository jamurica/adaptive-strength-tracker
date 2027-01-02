import { CalendarDays, ChartColumn, Dumbbell, Flag, HeartPulse, LayoutDashboard, LibraryBig, ListChecks, Ruler, Settings2, SlidersHorizontal, Timer, Weight, X } from 'lucide-react'
import { Suspense, lazy, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { Dashboard } from './dashboard'
import { isDay } from './dates'
import { EquipmentPage } from './equipment'
import { TrainingHistory } from './history'
import { messages } from './messages'
import { askAtLink, links, staysOnPage } from './navigation'
import { PageBoundary } from './page-boundary'
import { RecordsPage } from './records'
import { TrainPage } from './train'
import { Feedback, PageHeader } from './ui'
import { WorkoutPage } from './workout'
import { WorkoutNotice } from './workout-notice'
import { WorkoutScreenPage } from './workout-screen'

// The workout screen is part of the main bundle: a started workout goes on without a connection.

// Chart pages load Recharts on demand, so the main bundle does not grow (DECISIONS 038).
const ProgressPage = lazy(() => import('./progress').then((module) => ({ default: module.ProgressPage })))
const MuscleVolumePage = lazy(() => import('./muscle-volume').then((module) => ({ default: module.MuscleVolumePage })))
// The map carries its own drawing and needs no chart library.
const MuscleMapPage = lazy(() => import('./muscle-map').then((module) => ({ default: module.MuscleMapPage })))
const PeriodComparisonPage = lazy(
  () => import('./period-comparison').then((module) => ({ default: module.PeriodComparisonPage })),
)
// The library and its administration are opened now and then.
const ExerciseLibrary = lazy(() => import('./catalog').then((module) => ({ default: module.ExerciseLibrary })))
const Administration = lazy(() => import('./catalog').then((module) => ({ default: module.Administration })))
const CardioPage = lazy(() => import('./cardio').then((module) => ({ default: module.CardioPage })))
const MonthSummaryPage = lazy(() => import('./month-summary').then((module) => ({ default: module.MonthSummaryPage })))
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

// The plan is set up once and changed now and then.
const MyPlanPage = lazy(() => import('./my-plan').then((module) => ({ default: module.MyPlanPage })))

// Settings and body measurements change now and then, so their pages load on demand.
const BodyMeasurementsPage = lazy(() => import('./body').then((module) => ({ default: module.BodyMeasurementsPage })))
const SettingsPage = lazy(() => import('./settings').then((module) => ({ default: module.SettingsPage })))

const navigation = [
  { href: links.dashboard, label: messages.dashboard, icon: LayoutDashboard },
  { href: links.train, label: messages.train.title, icon: Timer, section: '#/train/' },
  { href: links.history, label: messages.history, icon: CalendarDays, section: '#/history/' },
  // One entry with three tabs: the proposed workout, the own plan and the targets of all exercises.
  { href: links.nextWorkout, label: messages.planning.title, icon: ListChecks, section: links.progression },
  { href: links.goals, label: messages.goals.title, icon: Flag, section: '#/goals/' },
  { href: links.library, label: messages.library, icon: LibraryBig },
  { href: links.analyticsVolume, label: messages.analytics.title, icon: ChartColumn, section: '#/analytics/' },
  { href: links.cardio, label: messages.cardio.title, icon: HeartPulse },
  { href: links.equipment, label: messages.equipment, icon: Weight },
  { href: links.body, label: messages.bodyMeasurements, icon: Ruler },
  { href: links.administration, label: messages.administration, icon: Settings2 },
  { href: links.settings, label: messages.settings.title, icon: SlidersHorizontal, section: links.settings },
]

function subscribeToRoute(change: () => void) {
  const follow = (event: HashChangeEvent) => { if (!staysOnPage(event)) change() }
  window.addEventListener('hashchange', follow)
  document.addEventListener('click', askAtLink)
  return () => {
    window.removeEventListener('hashchange', follow)
    document.removeEventListener('click', askAtLink)
  }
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
    // A page that starts with a field to fill in has put the focus there already.
    if (!main.current?.contains(document.activeElement) || document.activeElement === main.current) {
      main.current?.focus({ preventScroll: true })
    }
  }, [route])
  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(null), 8000)
    return () => window.clearTimeout(timer)
  }, [notice])

  const savedMatch = /^#\/history\/saved\/([a-z0-9,-]+)$/i.exec(route)
  const monthMatch = /^#\/history\/month(?:\/(\d{4}-\d{2}))?$/.exec(route)
  const dayMatch = /^#\/history\/day\/(\d{4}-\d{2}-\d{2})$/.exec(route)
  const yearMatch = /^#\/history\/year(?:\/(\d{4}))?$/.exec(route)
  const trainMatch = /^#\/train\/([a-z0-9-]+)$/i.exec(route)
  const workoutMatch = /^#\/workouts\/([a-z0-9-]+)$/i.exec(route)
  const recordsMatch = /^#\/exercises\/([a-z0-9-]+)\/records$/i.exec(route)
  const progressMatch = /^#\/exercises\/([a-z0-9-]+)\/progress$/i.exec(route)
  const goalMatch = /^#\/goals\/([a-z0-9-]+)$/i.exec(route)
  let page
  if (route === links.dashboard) page = <Dashboard />
  else if (route === links.history) page = <TrainingHistory notify={setNotice} />
  else if (route === links.historyCalendar) page = <TrainingHistory view="calendar" notify={setNotice} />
  else if (dayMatch && isDay(dayMatch[1])) page = <TrainingHistory view="calendar" day={dayMatch[1]} notify={setNotice} />
  else if (yearMatch) page = <TrainingHistory view="year" year={yearMatch[1]} notify={setNotice} />
  else if (savedMatch) page = <TrainingHistory key={savedMatch[1]} saved={savedMatch[1].split(',')} notify={setNotice} />
  else if (monthMatch) page = <MonthSummaryPage month={monthMatch[1] ?? null} />
  else if (route === links.notebookImport) page = <NotebookImportPage notify={setNotice} />
  else if (route === links.library) page = <ExerciseLibrary />
  else if (route === links.analyticsVolume) page = <MuscleVolumePage />
  else if (route === links.analyticsMap) page = <MuscleMapPage />
  else if (route === links.analyticsCompare) page = <PeriodComparisonPage />
  else if (route === links.nextWorkout) page = <NextWorkoutPage notify={setNotice} />
  else if (route === links.progression) page = <NextSessionPage notify={setNotice} />
  else if (route === links.myPlan) page = <MyPlanPage notify={setNotice} />
  else if (route === links.progressionHistory) page = <ProgressionHistoryPage />
  else if (route === links.goals) page = <GoalsPage notify={setNotice} />
  else if (goalMatch) page = <GoalPage key={goalMatch[1]} goalId={goalMatch[1]} notify={setNotice} />
  else if (route === links.equipment) page = <EquipmentPage notify={setNotice} />
  else if (route === links.cardio) page = <CardioPage notify={setNotice} />
  else if (route === links.body) page = <BodyMeasurementsPage notify={setNotice} />
  else if (route === links.administration) page = <Administration notify={setNotice} />
  else if (route === links.settings) page = <SettingsPage notify={setNotice} />
  else if (route === links.rememberedNames) page = <SettingsPage notify={setNotice} atNames />
  else if (route === links.train) page = <TrainPage />
  else if (trainMatch) page = <WorkoutScreenPage key={trainMatch[1]} id={trainMatch[1]} />
  else if (route === links.workoutNew) page = <WorkoutPage key="new" notify={setNotice} />
  else if (workoutMatch) page = <WorkoutPage key={workoutMatch[1]} id={workoutMatch[1]} notify={setNotice} />
  else if (recordsMatch) page = <RecordsPage key={recordsMatch[1]} exerciseId={recordsMatch[1]} />
  else if (progressMatch) page = <ProgressPage key={progressMatch[1]} exerciseId={progressMatch[1]} />
  else page = <PageHeader title={messages.missingPage}><a className="button secondary" href={links.dashboard}>{messages.backToDashboard}</a></PageHeader>

  return (
    <div className={trainMatch ? 'app-shell focused' : 'app-shell'}>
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
        {/* The workout screen says where the workout is saved; an older message would only take its space. */}
        {notice && !trainMatch && <div className="notification">
          <Feedback text={notice} />
          <button type="button" className="icon-button" aria-label={messages.close} onClick={() => setNotice(null)}>
            <X size={18} aria-hidden="true" />
          </button>
        </div>}
        <WorkoutNotice hidden={Boolean(trainMatch) || route === links.train} />
        {/* The months are one page and so are the years, so a step from one to the next keeps it, and with it the focus. */}
        <PageBoundary key={monthMatch ? links.month() : yearMatch ? links.year() : route}><Suspense fallback={<p className="loading" role="status">{messages.loading}</p>}>{page}</Suspense></PageBoundary>
      </main>
    </div>
  )
}

