import { messages } from './messages'
import { links } from './navigation'

const copy = messages.analytics

/** Links between the analytics views. Each view is its own route, so these are links, not ARIA tabs. */
export function AnalyticsTabs({ current }: { current: string }) {
  const tabs = [
    { href: links.analyticsVolume, label: copy.volumeTab },
    { href: links.analyticsMap, label: copy.mapTab },
    { href: links.analyticsCompare, label: copy.compareTab },
  ]
  return (
    <nav className="segmented analytics-tabs" aria-label={copy.tabs}>
      {tabs.map(({ href, label }) => (
        <a key={href} href={href} aria-current={current === href ? 'page' : undefined}>{label}</a>
      ))}
    </nav>
  )
}
