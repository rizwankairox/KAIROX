import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

// npm run dev           → local dev server
// npm run build         → dist/ (normal, for hosting: Vercel / Netlify / any static host)
// npm run build:single  → dist-single/index.html (one self-contained file you can double-click)
export default defineConfig(({ mode }) => ({
  base: './',
  plugins: mode === 'single' ? [viteSingleFile()] : [],
  build: {
    outDir: mode === 'single' ? 'dist-single' : 'dist',
    target: 'es2020',
    assetsInlineLimit: mode === 'single' ? 100000000 : 4096,
    copyPublicDir: true,
    chunkSizeWarningLimit: 1500,
  },
}));
