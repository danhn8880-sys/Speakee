import AppRouter from '@/router/AppRouter';
import '@/index.css';
import './App.css';
import { Toaster, toast } from 'react-hot-toast';
import PWAInstallPrompt from '@/components/PWAInstallPrompt';
import { QueryProvider } from '@/providers/QueryProvider';
import { AudioPlayerProvider } from '@/context/AudioPlayerContext';
import { useEffect } from 'react';

function App() {

  useEffect(() => {
    // Listen for push notifications when app is open
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.addEventListener('message', (event) => {
        if (event.data.type === 'PUSH_NOTIFICATION') {
          const notification = event.data.data;

          // Get notification icon based on type
          const iconMap: Record<string, string> = {
            'daily_reminder': '📚',
            'achievement': '🏆',
            'streak_warning': '🔥',
            'progress_report': '📊',
            'task_completed': '✅'
          };
          const icon = iconMap[notification.data.type] || '🔔';

          // Show in-app toast notification
          toast(notification.body, {
            icon,
            duration: 5000,
            position: 'top-right',
          });
        }
      });
    }
  }, []);

  return (
    <QueryProvider>
      <AudioPlayerProvider>
        <div className="min-h-screen bg-transparent">
          <PWAInstallPrompt />
          <AppRouter />
          <Toaster
            position="bottom-center"
            reverseOrder={false}
            containerStyle={{
              bottom: '4.5rem',
            }}
            toastOptions={{
              style: {
                background: '#333',
                color: '#fff',
              },
            }}
          />
        </div>
      </AudioPlayerProvider>
    </QueryProvider>
  );

}

export default App;