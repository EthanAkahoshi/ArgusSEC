import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv, type Plugin } from 'vite'

// Build-only: the dev server needs inline scripts (React refresh) that this policy would block.
function contentSecurityPolicy(env: Record<string, string>): Plugin {
  const apis = [env.VITE_API_BASE_URL, env.VITE_SUPABASE_URL].map((url) => new URL(url).origin)
  const policy = [
    "default-src 'self'",
    "script-src 'self'",
    // shortcut: inline styles allowed because UI libraries set them; drop if a build shows none are needed.
    "style-src 'self' 'unsafe-inline'",
    `connect-src 'self' ${apis.join(' ')}`,
    "img-src 'self' data:",
    "font-src 'self' data:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
  ].join('; ')
  return {
    name: 'content-security-policy',
    apply: 'build',
    transformIndexHtml: () => [
      { tag: 'meta', attrs: { 'http-equiv': 'Content-Security-Policy', content: policy }, injectTo: 'head-prepend' },
    ],
  }
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss(), contentSecurityPolicy(loadEnv(mode, import.meta.dirname, 'VITE_'))],
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, './src'),
    },
  },
}))
