import { defineConfig } from 'vitest/config'
import { loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { contasVisiveis } from './src/config/flagContas.ts'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, import.meta.dirname, 'VITE_')

  return {
    plugins: [react(), tailwindcss()],
    define: {
      __CONTAS_VISIVEIS__: JSON.stringify(contasVisiveis(env.VITE_ENABLE_ACCOUNT_UI, process.env.VERCEL_ENV)),
    },
    test: {
      environment: 'node',
      include: ['src/**/*.test.{ts,tsx}', 'api/**/*.test.ts'],
    },
  }
})
