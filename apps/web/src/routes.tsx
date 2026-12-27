import { useCallback, useEffect, useRef } from 'react'
import { Navigate, Route, Routes, useNavigate } from 'react-router'
import { AppShell } from './components/layout/AppShell'
import { CONTAS_VISIVEIS } from './config/contas'
import { itensNavegacao } from './config/navegacao'
import { useAnalise } from './hooks/useAnalise'
import { usePerfil } from './hooks/usePerfil'
import { ContaPage } from './pages/ContaPage'
import { FormPage } from './pages/FormPage'
import { InicioPage } from './pages/InicioPage'
import { LandingPage } from './pages/LandingPage'
import { ProcessingPage } from './pages/ProcessingPage'
import { RelatorioLayout } from './pages/relatorio/RelatorioLayout'

function Inicial() {
  const navigate = useNavigate()
  const { resultado, reiniciar } = useAnalise()
  const { candidato } = usePerfil()
  return (
    <LandingPage
      temPerfil={candidato.nome.trim() !== ''}
      temAnalise={resultado !== null}
      onPerfil={() => navigate('/perfil')}
      onAnalise={() => navigate('/analise')}
      onNovaAnalise={reiniciar}
    />
  )
}

function Conta({ modo }: { modo: 'entrar' | 'criar' }) {
  const navigate = useNavigate()
  const { resultado } = useAnalise()
  return <ContaPage modo={modo} onContinuar={() => navigate(resultado ? '/analise' : '/perfil')} />
}

function Perfil() {
  const { concluirFormulario } = useAnalise()
  return <FormPage onConcluir={concluirFormulario} />
}

function Processando() {
  const { candidato, finalizarProcessamento, cancelarProcessamento } = useAnalise()
  // A tela reinicia o cronômetro se a função mudar; por isso ela é estável.
  const finalizarRef = useRef(finalizarProcessamento)
  finalizarRef.current = finalizarProcessamento
  const finalizar = useCallback(() => void finalizarRef.current(), [])

  // Sair da tela, por qualquer caminho, cancela a análise em andamento.
  useEffect(() => cancelarProcessamento, [cancelarProcessamento])

  if (!candidato) return <Navigate to="/perfil" replace />
  return <ProcessingPage onFinalizado={finalizar} />
}

export function Rotas() {
  return (
    <Routes>
      <Route index element={<Inicial />} />
      {CONTAS_VISIVEIS && (
        <>
          <Route path="entrar" element={<Conta modo="entrar" />} />
          <Route path="criar-conta" element={<Conta modo="criar" />} />
        </>
      )}
      <Route element={<AppShell />}>
        <Route path="inicio" element={<InicioPage />} />
        <Route path="processando" element={<Processando />} />
        <Route path="perfil/:aba?" element={<Perfil />} />
        <Route element={<RelatorioLayout />}>
          {itensNavegacao
            .filter((item) => item.componente)
            .map((item) => (
              <Route key={item.id} path={item.rota} element={null} />
            ))}
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
