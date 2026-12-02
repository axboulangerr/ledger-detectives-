import { rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Le build part dans ../docs (GitHub Pages, dossier /docs). On ne vide pas docs/ :
// il contient aussi le guide étudiant et les slides. On ne remplace que les fichiers du site.
const docs = fileURLToPath(new URL('../docs', import.meta.url))
const cleanSiteFiles = () => ({
  name: 'clean-site-files',
  apply: 'build',
  buildStart() {
    for (const p of ['assets', 'data']) rmSync(`${docs}/${p}`, { recursive: true, force: true })
  },
})

export default defineConfig({
  base: './',
  plugins: [react(), cleanSiteFiles()],
  build: { outDir: docs, emptyOutDir: false },
  server: { port: 5173 },
})
