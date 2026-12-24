import { messages } from './messages'
import { links } from './navigation'
import { ViewTabs } from './ui'

const copy = messages.analytics

export function AnalyticsTabs({ current }: { current: string }) {
  return (
    <ViewTabs label={copy.tabs} current={current} tabs={[
      { href: links.analyticsVolume, label: copy.volumeTab },
      { href: links.analyticsMap, label: copy.mapTab },
      { href: links.analyticsCompare, label: copy.compareTab },
    ]} />
  )
}
