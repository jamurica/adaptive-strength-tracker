import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from '../app'
import { FeedbackNote } from '../feedback-note'
import { guardFormFields } from '../form-fields'
import '../styles.css'
import { workoutStore } from '../workout-store'
import { demoFetch } from './answers'
import type { DemoIndex } from './answers'
import { DemoBar, DemoNote } from './bar'
import { stopClock } from './clock'
import { copy } from './copy'
import './demo.css'

// The online demo: the same application, with a clock that stands still and answers from files
// (docs/plans/online-demo.md). Vite puts this file in place of ../main.tsx in the mode "demo".

const ownTexts = [copy.notSaved, copy.notPrepared, copy.notLoaded]
const demoNote = (text: string) => ownTexts.includes(text) ? <DemoNote text={text} /> : null

const refuse = () => { throw new Error(copy.notSaved) }

/** The links of the exports name the API, so their files come from the prepared answers as well. */
async function download(event: MouseEvent) {
  const link = event.target instanceof Element ? event.target.closest<HTMLAnchorElement>('a[download]') : null
  const address = link?.getAttribute('href')
  if (!address?.startsWith('/')) return
  event.preventDefault()
  const response = await window.fetch(address)
  if (!response.ok) return window.alert(copy.notPrepared)
  const file = document.createElement('a')
  file.href = URL.createObjectURL(await response.blob())
  file.download = address.split('/').at(-1)!
  file.click()
  URL.revokeObjectURL(file.href)
}

async function start() {
  const root = document.getElementById('root')!
  const original = window.fetch.bind(window)
  const response = await original('demo/index.json').catch(() => null)
  if (!response?.ok) {
    root.textContent = copy.notLoaded
    return
  }
  const index = await response.json() as DemoIndex
  stopClock(index.today)
  window.fetch = demoFetch(index, original)
  // A workout in progress is kept in the browser. The demo keeps nothing there either.
  Object.assign(workoutStore, { put: refuse, update: refuse, keepCatalog: () => {}, keepLog: () => {} })
  document.addEventListener('click', (event) => void download(event))
  guardFormFields()
  const [year, month] = index.today.split('-').map(Number)
  const lastMonth = new Date(Date.UTC(year, month - 2, 1)).toISOString().slice(0, 7)
  createRoot(root).render(
    <StrictMode>
      <FeedbackNote value={demoNote}>
        <DemoBar goal={index.goal} month={lastMonth} />
        <App />
      </FeedbackNote>
    </StrictMode>,
  )
}

void start()
