import { HashRouter } from 'react-router'
import { AnaliseProvider } from './hooks/useAnalise'
import { PerfilProvider } from './hooks/usePerfil'
import { Rotas } from './routes'

function App() {
  return (
    <HashRouter>
      <PerfilProvider>
        <AnaliseProvider>
          <Rotas />
        </AnaliseProvider>
      </PerfilProvider>
    </HashRouter>
  )
}

export default App
