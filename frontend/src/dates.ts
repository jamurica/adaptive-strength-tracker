import { locale } from './messages'

export function dateKey(date: Date): string {
  const year = String(date.getFullYear()).padStart(4, '0')
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export function fromDateKey(key: string): Date {
  const [year, month, day] = key.split('-').map(Number)
  return calendarDate(year, month - 1, day)
}

/** Whether a text is a day of the calendar: February 30 is none. */
export const isDay = (key: string) => dateKey(fromDateKey(key)) === key

function calendarDate(year: number, month: number, day: number): Date {
  const date = new Date(2000, 0, 1, 12)
  date.setFullYear(year, month, day)
  return date
}

export function formatDate(key: string, options: Intl.DateTimeFormatOptions = { dateStyle: 'medium' }) {
  return new Intl.DateTimeFormat(locale, options).format(fromDateKey(key))
}

/** The day `amount` days after a day, or before it with a negative amount. */
export function addDays(key: string, amount: number): string {
  const [year, month, day] = key.split('-').map(Number)
  return dateKey(calendarDate(year, month - 1, day + amount))
}

export function firstOfMonth(date: Date): Date {
  return calendarDate(date.getFullYear(), date.getMonth(), 1)
}

export function shiftMonth(date: Date, amount: number): Date {
  return calendarDate(date.getFullYear(), date.getMonth() + amount, 1)
}

export function calendarDays(month: Date): (Date | null)[] {
  const first = firstOfMonth(month)
  const offset = (first.getDay() + 6) % 7
  const length = calendarDate(first.getFullYear(), first.getMonth() + 1, 0).getDate()
  return [
    ...Array<null>(offset).fill(null),
    ...Array.from({ length }, (_, index) => calendarDate(first.getFullYear(), first.getMonth(), index + 1)),
  ]
}
