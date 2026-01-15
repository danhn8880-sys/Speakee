import { useEffect, useState } from 'react';
import { useRegisterSW } from 'virtual:pwa-register/react';
import { XMarkIcon, ArrowPathIcon, CheckCircleIcon } from '@heroicons/react/24/outline'; 

interface BeforeInstallPromptEvent extends Event {
  readonly platforms: Array<string>;
  readonly userChoice: Promise<{ outcome: 'accepted' | 'dismissed'; platform: string }>;
  prompt(): Promise<void>;
}

declare global {
  interface WindowEventMap {
    beforeinstallprompt: BeforeInstallPromptEvent;
  }
}

export default function PWAInstallPrompt() {
  // --- PHẦN 1: XỬ LÝ CẬP NHẬT PWA ---
  const {
    offlineReady: [offlineReady, setOfflineReady],
    needRefresh: [needRefresh, setNeedRefresh],
    updateServiceWorker,
  } = useRegisterSW({
    onRegistered(r) {
      console.log('Service Worker đã được đăng ký.');
      r && setInterval(() => {
        r.update();
      }, 5 * 60 * 1000); // 5 phút
    },
    onRegisterError(error) {
      console.log('Lỗi đăng ký Service Worker:', error);
    },
  });

  const closeUpdatePrompt = () => {
    setOfflineReady(false);
    setNeedRefresh(false);
  };

  // --- PHẦN 2: XỬ LÝ CÀI ĐẶT PWA ---
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    const handler = (e: BeforeInstallPromptEvent) => {
      e.preventDefault();
      setDeferredPrompt(e);
      console.log('Sẵn sàng để cài đặt PWA (beforeinstallprompt fired)');
    };

    window.addEventListener('beforeinstallprompt', handler);

    window.addEventListener('appinstalled', () => {
      setDeferredPrompt(null); 
      console.log('PWA đã được cài đặt thành công');
    });

    return () => {
      window.removeEventListener('beforeinstallprompt', handler);
    };
  }, []);

  const handleInstallClick = async () => {
    if (!deferredPrompt) return;
    deferredPrompt.prompt(); 
    const { outcome } = await deferredPrompt.userChoice;
    console.log(`Phản hồi của người dùng về prompt cài đặt: ${outcome}`);
    setDeferredPrompt(null);
  };

  // --- PHẦN 3: GIAO DIỆN HIỂN THỊ CÁC THÔNG BÁO ---
  if (!needRefresh && !deferredPrompt && !offlineReady) {
    return null; 
  }
  return (
    <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-50 p-4 rounded-lg shadow-xl
                    bg-primary-700 dark:bg-primary-900 text-white flex items-center space-x-4">
      {offlineReady && !needRefresh && ( 
        <div className="flex items-center space-x-2">
          <CheckCircleIcon className="h-6 w-6 text-green-300" />
          <p>Ứng dụng sẵn sàng hoạt động offline!</p>
          <button onClick={closeUpdatePrompt} className="p-1 rounded-full hover:bg-primary-600 dark:hover:bg-primary-800">
            <XMarkIcon className="h-5 w-5" /> 
          </button>
        </div>
      )}

      {needRefresh && ( 
        <div className="flex flex-col items-center gap-2">
          <p className="flex items-center gap-2">
            <ArrowPathIcon className="h-5 w-5 animate-spin" /> Đã có phiên bản mới!
          </p>
          <div className="flex gap-2">
            <button
              onClick={() => updateServiceWorker(true)} 
              className="px-3 py-1 rounded bg-white text-primary-700 font-semibold hover:bg-gray-100"
            >
              Tải lại ngay
            </button>
            <button
              onClick={closeUpdatePrompt}
              className="px-3 py-1 rounded border border-white text-white hover:bg-white hover:text-primary-700"
            >
              Để sau
            </button>
          </div>
        </div>
      )}

      {deferredPrompt && !needRefresh && ( 
        <div className="flex items-center space-x-4">
          <p>Cài đặt Speakee AI để có trải nghiệm tốt hơn!</p>
          <button
            onClick={handleInstallClick}
            className="px-4 py-2 bg-white text-primary-700 font-semibold rounded-md shadow-md
                       hover:bg-gray-100 transition-colors duration-200"
          >
            Cài đặt
          </button>
          <button 
            onClick={() => setDeferredPrompt(null)} 
            className="p-1 rounded-full hover:bg-primary-600 dark:hover:bg-primary-800"
            aria-label="Đóng thông báo cài đặt"
          >
            <XMarkIcon className="h-5 w-5" /> 
          </button>
        </div>
      )}
    </div>
  );
}