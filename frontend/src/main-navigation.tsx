import { ChartColumn, CalendarDays, ChevronDown, Flag, HeartPulse, LayoutDashboard, LibraryBig, ListChecks, Menu, Ruler, Settings2, SlidersHorizontal, Timer, Weight } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, MouseEvent } from 'react'
import { messages } from './messages'
import { links } from './navigation'
import { currentPage } from './navigation-format'
import type { NavigationEntry } from './navigation-format'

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
] satisfies (NavigationEntry & { icon: unknown })[]

/**
 * The pages of AST. On a narrow screen they stand behind one button with the name of the present page,
 * so that the page itself begins at once. On a wide one the style always shows them.
 */
export function MainNavigation({ route }: { route: string }) {
  const [open, setOpen] = useState(false)
  const button = useRef<HTMLButtonElement>(null)
  const area = useRef<HTMLDivElement>(null)
  // Another page, also by the Back button, begins with a closed menu.
  const [shownRoute, setShownRoute] = useState(route)
  if (shownRoute !== route) {
    setShownRoute(route)
    setOpen(false)
  }

  useEffect(() => {
    if (!open) return
    // Not before the click is over: the page moves up when the menu closes, and a tap would miss its button.
    const outside = (event: globalThis.MouseEvent) => {
      if (event.target instanceof Node && !area.current?.contains(event.target)) setOpen(false)
    }
    document.addEventListener('click', outside)
    return () => document.removeEventListener('click', outside)
  }, [open])

  function onKeyDown(event: KeyboardEvent) {
    if (event.key !== 'Escape' || !open) return
    setOpen(false)
    button.current?.focus()
  }

  function onChoice(event: MouseEvent<HTMLAnchorElement>) {
    // The page that is open already stays, and so does the focus: nothing else would take it.
    if (!open || event.currentTarget.getAttribute('href') !== route) return
    setOpen(false)
    button.current?.focus()
  }

  return (
    <div className="navigation-area" ref={area} onKeyDown={onKeyDown}>
      <button type="button" className="button secondary navigation-toggle" ref={button} aria-expanded={open} aria-controls="main-navigation"
        onClick={() => setOpen(!open)}>
        <Menu size={19} aria-hidden="true" />
        <span><span className="sr-only">{messages.menu} </span>{currentPage(route, navigation)}</span>
        <ChevronDown size={17} aria-hidden="true" />
      </button>
      <nav id="main-navigation" className="navigation" data-open={open} aria-label={messages.mainNavigation}>
        {navigation.map(({ href, label, icon: Icon, section }) => (
          <a key={href} href={href} onClick={onChoice} aria-current={route === href || (section && route.startsWith(section)) ? 'page' : undefined}>
            <Icon size={19} aria-hidden="true" /><span>{label}</span>
          </a>
        ))}
      </nav>
    </div>
  )
}
