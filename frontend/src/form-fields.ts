/** "72,5", also with spaces around it as in a pasted table. */
const decimalComma = /^\s*\d*,\d*\s*$/

const isNumberField = (target: EventTarget | null): target is HTMLInputElement =>
  target instanceof HTMLInputElement && target.type === 'number'

/** The wheel scrolls the page. By default it would also change the number under the pointer. */
function keepOnWheel(event: WheelEvent) {
  const field = event.target
  if (!isNumberField(field) || field !== document.activeElement) return
  // A number field ignores the wheel while it has no focus, and gets it back right after the event.
  field.blur()
  window.setTimeout(() => {
    if (document.activeElement === document.body) field.focus({ preventScroll: true })
  })
}

/** Chrome drops a comma when its own language writes a decimal point, so that 72,5 becomes 725. */
function acceptComma(event: InputEvent) {
  if (!isNumberField(event.target) || !event.data || !decimalComma.test(event.data)) return
  event.preventDefault()
  // The only way that keeps the caret and the browser's own undo in a number field.
  document.execCommand('insertText', false, event.data.trim().replace(',', '.'))
}

/** A field in a folded section cannot take the focus, and the browser would refuse the form in silence. */
function unfold(event: Event) {
  let section = event.target instanceof Element ? event.target.closest<HTMLDetailsElement>('details:not([open])') : null
  while (section) {
    section.open = true
    section = section.parentElement?.closest<HTMLDetailsElement>('details:not([open])') ?? null
  }
}

/** Keeps what is typed in every form of the application as it was typed, and shows what a form refuses. */
export function guardFormFields() {
  document.addEventListener('wheel', keepOnWheel, { passive: true })
  document.addEventListener('beforeinput', acceptComma)
  document.addEventListener('invalid', unfold, true)
}
