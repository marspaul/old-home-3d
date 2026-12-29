import { defineConfig } from 'vite';

// 腳踏車和騎士借用 ../ride_web/src/bike.js，three 要用這裡的同一份
export default defineConfig({
  resolve: { dedupe: ['three'] },
  server: { fs: { allow: ['..'] } },
});
