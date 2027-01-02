/** Every "now" of the application becomes noon of one day, in the time zone of the visitor. */
export function stopClock(day: string) {
  const [year, month, date] = day.split('-').map(Number)
  const moment = new Date(year, month - 1, date, 12).getTime()
  window.Date = new Proxy(Date, {
    construct: (target, values) => Reflect.construct(target, values.length ? values : [moment]) as Date,
    apply: (target) => new target(moment).toString(),
    get: (target, name) => name === 'now' ? () => moment : Reflect.get(target, name) as unknown,
  })
}
