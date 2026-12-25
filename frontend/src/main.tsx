import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from './app'
import { guardFormFields } from './form-fields'
import './styles.css'

guardFormFields()
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
