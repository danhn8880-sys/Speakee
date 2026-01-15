import { useState, useEffect } from 'react';
import { notificationService } from '@/services/notificationService';
import { Bell, BellOff } from 'lucide-react';
import toast from 'react-hot-toast';

export default function NotificationToggle() {
    const [isSubscribed, setIsSubscribed] = useState(false);
    const [isLoading, setIsLoading] = useState(false);

    useEffect(() => {
        // Check if already subscribed
        const checkSubscription = async () => {
            try {
                if ('serviceWorker' in navigator) {
                    const registration = await navigator.serviceWorker.ready;
                    const subscription = await registration.pushManager.getSubscription();
                    setIsSubscribed(!!subscription);
                }
            } catch (error) {
                console.error('Error checking subscription:', error);
            }
        };
        checkSubscription();
    }, []);

    const handleToggle = async () => {
        setIsLoading(true);
        try {
            if (isSubscribed) {
                // Unsubscribe
                await notificationService.unsubscribe();
                setIsSubscribed(false);
                toast.success('Đã tắt thông báo');
            } else {
                // Subscribe
                await notificationService.subscribe();
                setIsSubscribed(true);
                toast.success('Đã bật thông báo! 🔔');
            }
        } catch (error: any) {
            console.error('Toggle notification error:', error);
            toast.error(error.message || 'Có lỗi xảy ra');
        } finally {
            setIsLoading(false);
        }
    };

    const handleTest = async () => {
        try {
            await notificationService.testNotification(
                '🎉 Test Notification',
                'Đây là thông báo test từ hệ thống!',
                'test'
            );
            toast.success('Đã gửi test notification!');
        } catch (error) {
            toast.error('Lỗi khi gửi test notification');
        }
    };

    return (
        <div className="flex items-center gap-2">
            {/* Toggle Button */}
            <button
                onClick={handleToggle}
                disabled={isLoading}
                className={`
          flex items-center gap-2 px-4 py-2 rounded-lg font-medium
          transition-all duration-200
          ${isSubscribed
                        ? 'bg-green-600 hover:bg-green-700 text-white'
                        : 'bg-gray-200 hover:bg-gray-300 text-gray-700'
                    }
          ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}
        `}
            >
                {isSubscribed ? <Bell size={18} /> : <BellOff size={18} />}
                <span>{isSubscribed ? 'Thông báo: Bật' : 'Thông báo: Tắt'}</span>
            </button>

            {/* Test Button (only show when subscribed) */}
            {isSubscribed && (
                <button
                    onClick={handleTest}
                    className="px-4 py-2 rounded-lg font-medium bg-blue-600 hover:bg-blue-700 text-white transition-all duration-200"
                >
                    Test 🔔
                </button>
            )}
        </div>
    );
}
