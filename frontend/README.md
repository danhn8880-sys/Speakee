# 🚀 English AI PWA

Progressive Web App (PWA) để học tiếng Anh thông minh với AI - Trải nghiệm như ứng dụng native!

## ✨ Tính năng PWA

- ✅ **Cài đặt như app native** - Không cần App Store
- ✅ **Hoạt động offline** - Học mọi lúc mọi nơi
- ✅ **Không có thanh địa chỉ** - Trải nghiệm fullscreen
- ✅ **Tự động cập nhật** - Luôn có phiên bản mới nhất
- ✅ **Fast & Lightweight** - Tải nhanh, chiếm ít dung lượng

## 🎯 Quick Start

### Cài đặt dependencies
\`\`\`bash
npm install
\`\`\`

### Chạy development
\`\`\`bash
npm run dev
\`\`\`

### Build production
\`\`\`bash
npm run build
npm run preview
\`\`\`

## 📱 Cách Cài Đặt PWA

### iPhone/iPad (Safari)
1. Mở website trong Safari
2. Nhấn nút **Share** (chia sẻ)
3. Chọn **"Add to Home Screen"**
4. App xuất hiện trên màn hình chính ✨

### Android (Chrome)
1. Mở website trong Chrome
2. Nhấn menu (3 chấm)
3. Chọn **"Add to Home screen"**
4. Xong! 🎉

### Desktop (Chrome/Edge)
1. Nhấn icon **Install** ở thanh địa chỉ
2. Xác nhận cài đặt
3. App mở trong cửa sổ riêng như desktop app 💻

## 🎨 Tùy chỉnh Icons

Nếu muốn thay đổi icon app:

1. Edit file \`public/icon.svg\`
2. Chạy:
\`\`\`bash
npm run generate-icons
\`\`\`

Sẽ tự động tạo tất cả các kích thước icon cần thiết!

## 📚 Tech Stack

- **React** 19.1.1 - UI Framework
- **TypeScript** 5+ - Type Safety
- **Tailwind CSS** 3 - Utility-First Styling
- **Vite** 7.1.7 - Build Tool
- **React Router** 6 - Client-side Routing
- **vite-plugin-pwa** - PWA Support
- **Workbox** - Service Worker & Caching

## 🔧 Cấu hình PWA

Xem file \`vite.config.js\` để tùy chỉnh:
- App name, colors, icons
- Cache strategies
- Offline behavior
- Update policies

Chi tiết đầy đủ trong [PWA_GUIDE.md](./PWA_GUIDE.md)

## 🧪 Test PWA

### Kiểm tra với Lighthouse
\`\`\`bash
npm run build
npm run preview
# Sau đó chạy Lighthouse trong Chrome DevTools
\`\`\`

### Test Offline
1. Mở Chrome DevTools (F12)
2. Vào tab **Network**
3. Chọn **Offline**
4. Reload trang - vẫn hoạt động! 🎊

## 📦 Deploy

### Vercel
\`\`\`bash
npm install -g vercel
vercel
\`\`\`

### Netlify
\`\`\`bash
npm run build
# Drag & drop folder 'dist' vào Netlify
\`\`\`

## 📖 Documentation

Xem [PWA_GUIDE.md](./PWA_GUIDE.md) để biết:
- Hướng dẫn chi tiết cài đặt và sử dụng
- Troubleshooting
- Best practices
- Customization options

## 🎯 PWA Features

### Service Worker
- ✅ Tự động cache static assets
- ✅ Cache API responses
- ✅ Offline fallback
- ✅ Background sync

### Manifest
- ✅ Standalone display mode
- ✅ Custom splash screen
- ✅ Theme color
- ✅ Icons cho tất cả platforms

### Native-like Experience
- ✅ No address bar
- ✅ Full screen
- ✅ iPhone notch support
- ✅ Pull-to-refresh disabled
- ✅ Native fonts và styling

## 🐛 Troubleshooting

**PWA không cài đặt được?**
- Đảm bảo đang dùng HTTPS (hoặc localhost)
- Check Console log (F12)
- Kiểm tra Service Worker đã registered

**Offline không hoạt động?**
- Clear cache và Service Worker
- Reload trang
- Check DevTools > Application > Cache Storage

Chi tiết trong [PWA_GUIDE.md](./PWA_GUIDE.md)

## 📄 License

MIT

---

**Enjoy your native-like PWA experience! 🎉**

Made with ❤️ for English learners
