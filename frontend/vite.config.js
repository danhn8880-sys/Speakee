import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'
import { fileURLToPath } from 'url'

// https://vite.dev/config/
export default defineConfig({
  server: {
    host: true,
    allowedHosts: ['english-ai-dev.dutai.site', 'ai-english.dutai.site'],
    // hmr: { host: 'english-ai-dev.dutai.site', protocol: 'wss', clientPort: 443 }
  },
  resolve: {
    alias: {
      // Giữ lại cách định nghĩa alias hiện tại vì nó tương thích tốt hơn với ES Modules
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  plugins: [
    react(),
    VitePWA({
      strategies: 'injectManifest',
      srcDir: 'public',
      filename: 'service-worker.js',
      registerType: 'autoUpdate',
      // Force reload khi có version mới
      injectRegister: 'auto',
      includeAssets: ['favicon.ico', 'apple-touch-icon.png', 'mask-icon.svg'],
      manifest: {
        name: 'English AI - Học Tiếng Anh Thông Minh',
        short_name: 'English AI',
        description: 'Ứng dụng học tiếng Anh thông minh với AI, giúp bạn nâng cao kỹ năng tiếng Anh hiệu quả',
        version: new Date().getTime().toString(), // Timestamp để force update
        theme_color: '#4F46E5',
        background_color: '#ffffff',
        display: 'standalone', // Ẩn thanh địa chỉ và các nút điều hướng của trình duyệt
        display_override: ['window-controls-overlay', 'standalone', 'minimal-ui'], // Tùy chọn hiển thị ưu tiên
        orientation: 'portrait-primary',
        scope: '/',
        start_url: '/',
        categories: ['education', 'productivity'],
        lang: 'vi',
        dir: 'ltr',
        prefer_related_applications: false, // Không ưu tiên app native
        related_applications: [],
        icons: [
          {
            src: 'pwa-192x192.png',
            sizes: '192x192',
            type: 'image/png',
            purpose: 'any'
          },
          {
            src: 'pwa-512x512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'any'
          },
          {
            src: 'pwa-192x192.png',
            sizes: '192x192',
            type: 'image/png',
            purpose: 'maskable'
          },
          {
            src: 'pwa-512x512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable'
          }
        ],
        // Thêm screenshots cho app store listing (tùy chọn)
        screenshots: [
          {
            src: 'screenshot-wide.png',
            sizes: '1280x720',
            type: 'image/png',
            form_factor: 'wide',
            label: 'English AI App Screenshot'
          },
          {
            src: 'screenshot-narrow.png',
            sizes: '750x1334',
            type: 'image/png',
            form_factor: 'narrow',
            label: 'English AI Mobile Screenshot'
          }
        ]
      },
      injectManifest: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2,woff,ttf,eot,json}'],
        maximumFileSizeToCacheInBytes: 5 * 1024 * 1024, // 5MB
      },
      devOptions: {
        enabled: true,
        type: 'module',
        navigateFallback: 'index.html'
      }
    })
  ],
  
})