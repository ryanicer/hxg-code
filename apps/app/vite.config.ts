import { defineConfig } from "vite";
import uni from "@dcloudio/vite-plugin-uni";
import { resolve } from "path";

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [uni()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  server: {
    proxy: {
      '/api': {
        // 联调时可经 VITE_API_TARGET 覆盖（如后端落在 DELL 192.168.5.230:8000），默认本机 8000
        target: process.env.VITE_API_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true
      }
    }
  },
  build: {
    rollupOptions: {
      external: [/@dcloudio\/uni-ui/],
      output: {
        manualChunks(id) {
          if (id.includes('@dcloudio/uni-ui')) {
            return 'uni-ui';
          }
        }
      }
    }
  },
  css: {
    preprocessorOptions: {
      scss: {
        quietDeps: true,
        additionalData: '@import "@/uni.scss";'
      }
    }
  }
});
