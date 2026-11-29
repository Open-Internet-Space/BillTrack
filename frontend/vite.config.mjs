import { defineConfig } from 'vitest/config';

export default defineConfig({
  build: {
    outDir: process.env.BUILD_PATH || 'build',
    assetsDir: 'static/assets',
  },
  server: {
    host: '127.0.0.1',
    proxy: {
      '/api/': 'http://127.0.0.1:9000',
      '/static/estate_app/': 'http://127.0.0.1:9000',
    },
  },
  test: { environment: 'jsdom', globals: true },
});
