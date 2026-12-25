import { Pencil, Plus, Weight } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { write } from './api'
import { useAction, useResource } from './hooks'
import { labels, messages } from './messages'
import type { Equipment, EquipmentInput } from './types'
import { Dialog, Feedback, Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.equipmentPage

const emptyEquipment: EquipmentInput = {
  name: '',
  gym_name: null,
  manufacturer: null,
  model: null,
  equipment_type: 'unknown',
  mechanical_ratio: null,
  load_increment_kg: null,
  available_loads_kg: [],
  loading_convention: 'unknown',
  execution: 'unknown',
}

export function EquipmentDialog({
  existing, gym = null, onClose, onSave,
}: {
  existing?: Equipment
  /** The gym to begin with for new equipment. */
  gym?: string | null
  onClose: () => void
  onSave: (equipment: Equipment) => void
}) {
  const [values, setValues] = useState<EquipmentInput>(() => existing ? {
    name: existing.name,
    gym_name: existing.gym_name,
    manufacturer: existing.manufacturer,
    model: existing.model,
    equipment_type: existing.equipment_type,
    mechanical_ratio: existing.mechanical_ratio,
    load_increment_kg: existing.load_increment_kg,
    available_loads_kg: existing.available_loads_kg,
    loading_convention: existing.loading_convention,
    execution: existing.execution,
  } : { ...emptyEquipment, gym_name: gym })
  const [loads, setLoads] = useState(() => values.available_loads_kg.join(', '))
  const [validation, setValidation] = useState<string | null>(null)
  const action = useAction()

  function update<K extends keyof EquipmentInput>(key: K, value: EquipmentInput[K]) {
    setValues((previous) => ({ ...previous, [key]: value }))
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const raw = loads.trim() ? loads.split(',').map((part) => part.trim()) : []
    const weights = raw.map(Number)
    if (raw.some((part, index) => !part || !Number.isFinite(weights[index]) || weights[index] < 0)) {
      setValidation(copy.invalidLoads)
      return
    }
    setValidation(null)
    const payload: EquipmentInput = {
      ...values,
      name: values.name.trim(),
      gym_name: values.gym_name?.trim() || null,
      manufacturer: values.manufacturer?.trim() || null,
      model: values.model?.trim() || null,
      available_loads_kg: weights,
    }
    void action.run(
      () => existing
        ? write<Equipment>(`/equipment/${existing.id}`, 'PUT', payload)
        : write<Equipment>('/equipment', 'POST', payload),
      onSave,
    )
  }

  return (
    <Dialog title={existing ? copy.edit : copy.add} onClose={onClose} busy={action.pending}>
      <form className="dialog-form" onSubmit={save}>
        <fieldset className="field-grid" disabled={action.pending}>
          <label>{copy.name}<input required value={values.name} onChange={(event) => update('name', event.currentTarget.value)} /></label>
          <label>{copy.gym}<input value={values.gym_name ?? ''} onChange={(event) => update('gym_name', event.currentTarget.value)} /></label>
          <label>{copy.type}
            <select value={values.equipment_type} onChange={(event) => update('equipment_type', event.currentTarget.value as EquipmentInput['equipment_type'])}>
              <Options labels={labels.equipmentType} />
            </select>
          </label>
          <label>{copy.convention}
            <select value={values.loading_convention} onChange={(event) => update('loading_convention', event.currentTarget.value as EquipmentInput['loading_convention'])}>
              <Options labels={labels.convention} />
            </select>
          </label>
          <label>{copy.execution}
            <select value={values.execution} onChange={(event) => update('execution', event.currentTarget.value as EquipmentInput['execution'])}>
              <Options labels={labels.execution} />
            </select>
          </label>
          <label>{copy.manufacturer}
            <input value={values.manufacturer ?? ''} onChange={(event) => update('manufacturer', event.currentTarget.value)} />
          </label>
          <label>{copy.model}<input value={values.model ?? ''} onChange={(event) => update('model', event.currentTarget.value)} /></label>
          <label>{copy.increment}
            <input type="number" step="any" min="0" inputMode="decimal" value={values.load_increment_kg ?? ''}
              onChange={(event) => update('load_increment_kg', event.currentTarget.value === '' ? null : event.currentTarget.valueAsNumber)} />
          </label>
          <label>{copy.ratio}
            <input type="number" step="any" min="0" inputMode="decimal" value={values.mechanical_ratio ?? ''}
              onChange={(event) => update('mechanical_ratio', event.currentTarget.value === '' ? null : event.currentTarget.valueAsNumber)} />
            <span className="hint">{copy.ratioHint}</span>
          </label>
          <label>{copy.loads}
            <input value={loads} inputMode="decimal" onChange={(event) => setLoads(event.currentTarget.value)} />
            <span className="hint">{copy.loadsHint}</span>
          </label>
        </fieldset>
        <Feedback text={validation ?? action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
          <button type="submit" className="button primary" disabled={action.pending}>{action.pending ? messages.saving : copy.save}</button>
        </div>
      </form>
    </Dialog>
  )
}

export function EquipmentPage({ notify }: { notify: (message: string) => void }) {
  const resource = useResource<Equipment[]>('/equipment')
  const [dialog, setDialog] = useState<Equipment | 'new' | null>(null)

  return (
    <>
      <PageHeader title={messages.equipment}>
        <button className="button primary" onClick={() => setDialog('new')}><Plus size={18} aria-hidden="true" />{copy.add}</button>
      </PageHeader>
      <ResourceFeedback {...resource} />
      {resource.data && (resource.data.length === 0 ? (
        <div className="panel empty-state"><Weight size={26} aria-hidden="true" /><p>{copy.empty}</p></div>
      ) : (
        <ul className="collection-grid">
          {resource.data.map((equipment) => (
            <li className="panel collection-card" key={equipment.id}>
              <div className="panel-heading">
                <h2>{equipment.name}</h2>
                <button className="icon-button" aria-label={copy.edit} onClick={() => setDialog(equipment)}><Pencil size={17} aria-hidden="true" /></button>
              </div>
              <p className="metadata muted">
                <span>{labels.equipmentType[equipment.equipment_type]}</span>
                {equipment.gym_name && <span>{equipment.gym_name}</span>}
              </p>
              <dl className="description-list">
                <div><dt>{copy.convention}</dt><dd>{labels.convention[equipment.loading_convention]}</dd></div>
                <div><dt>{copy.execution}</dt><dd>{labels.execution[equipment.execution]}</dd></div>
                {equipment.mechanical_ratio !== null && <div><dt>{copy.ratio}</dt><dd>{copy.ratioDisplay(equipment.mechanical_ratio)}</dd></div>}
                {equipment.load_increment_kg !== null && <div><dt>{copy.increment}</dt><dd>{copy.incrementDisplay(equipment.load_increment_kg)}</dd></div>}
                {equipment.available_loads_kg.length > 0 && <div><dt>{copy.loads}</dt><dd>{equipment.available_loads_kg.join(', ')}</dd></div>}
                {equipment.manufacturer && <div><dt>{copy.manufacturer}</dt><dd>{equipment.manufacturer}</dd></div>}
                {equipment.model && <div><dt>{copy.model}</dt><dd>{equipment.model}</dd></div>}
              </dl>
            </li>
          ))}
        </ul>
      ))}
      {dialog && (
        <EquipmentDialog existing={dialog === 'new' ? undefined : dialog} onClose={() => setDialog(null)} onSave={(equipment) => {
          notify(copy.saved(equipment.name))
          setDialog(null)
          resource.refresh()
        }} />
      )}
    </>
  )
}
