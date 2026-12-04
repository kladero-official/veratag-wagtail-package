import { cmsUiText } from './app/config/cmsUiText'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

document.title = cmsUiText.documentTitle

const rootElement = document.getElementById('veratag-admin-root')

if (rootElement === null) {
  throw new Error('Missing vera[tag] admin mount.')
}
{
  createRoot(rootElement).render(
    <StrictMode>
      <App />
    </StrictMode>,
  )
}
