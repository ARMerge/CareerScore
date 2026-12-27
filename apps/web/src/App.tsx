import { HashRouter } from 'react-router'
import { AnaliseProvider } from './hooks/AnaliseProvider'
import { PerfilProvider } from './hooks/PerfilProvider'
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
