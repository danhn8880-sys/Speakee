import { notificationService } from '@/services/notificationService';
import { Bell } from 'lucide-react';
import toast from 'react-hot-toast';
import { useEffect } from 'react';

export default function NotificationSettings() {
    useEffect(() => {
        document.title = 'Cài đặt thông báo - Speakee';
        return () => { document.title = 'Speakee'; };
    }, []);

    const handleEnable = async () => {
        try {
            await notificationService.subscribe();
            toast.success('✅ Đã bật thông báo!');
        } catch (error: any) {
            toast.error(error.message || 'Không thể bật thông báo');
        }
    };

    const handleTest = async () => {
        try {
            await notificationService.testNotification(
                '📚 Nhắc nhở học hàng ngày',
                'Đã đến giờ luyện phát âm! Học 10 phút thôi nào 🎯',
                'daily_reminder'
            );
            toast.success('Đã gửi thông báo test!');
        } catch (error) {
            toast.error('Lỗi khi gửi test');
        }
    };

    const handleTestAchievement = async () => {
        try {
            await notificationService.testNotification(
                '🏆 Thành tích mới!',
                'Chúc mừng! Bạn đã hoàn thành 50 conversations',
                'achievement'
            );
            toast.success('Đã gửi achievement notification!');
        } catch (error) {
            toast.error('Lỗi khi gửi test');
        }
    };

    const handleTestStreak = async () => {
        try {
            await notificationService.testNotification(
                '🔥 Cảnh báo Streak!',
                'Bạn sắp mất chuỗi 7 ngày học liên tiếp! Học ngay để giữ streak',
                'streak_warning'
            );
            toast.success('Đã gửi streak warning!');
        } catch (error) {
            toast.error('Lỗi khi gửi test');
        }
    };

    return (
        <div className="max-w-2xl mx-auto p-6 bg-white rounded-xl shadow-lg">
            <div className="flex items-center gap-3 mb-6">
                <Bell className="text-blue-600" size={28} />
                <h2 className="text-2xl font-bold text-gray-800">Quản lý Thông báo</h2>
            </div>

            <div className="space-y-4">
                {/* Enable Notifications */}
                <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                    <h3 className="font-semibold text-gray-800 mb-2">Bật thông báo</h3>
                    <p className="text-sm text-gray-600 mb-3">
                        Nhận thông báo khi có nhắc nhở học, thành tích mới, hoặc cảnh báo streak
                    </p>
                    <button
                        onClick={handleEnable}
                        className="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors"
                    >
                        Bật thông báo 🔔
                    </button>
                </div>

                {/* Test Notifications */}
                <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                    <h3 className="font-semibold text-gray-800 mb-3">Test thông báo</h3>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                        <button
                            onClick={handleTest}
                            className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white font-medium rounded-lg transition-colors text-sm"
                        >
                            📚 Daily Reminder
                        </button>
                        <button
                            onClick={handleTestAchievement}
                            className="px-4 py-2 bg-yellow-600 hover:bg-yellow-700 text-white font-medium rounded-lg transition-colors text-sm"
                        >
                            🏆 Achievement
                        </button>
                        <button
                            onClick={handleTestStreak}
                            className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white font-medium rounded-lg transition-colors text-sm"
                        >
                            🔥 Streak Warning
                        </button>
                    </div>
                </div>

                {/* Info */}
                <div className="p-4 bg-green-50 rounded-lg border border-green-200">
                    <h3 className="font-semibold text-gray-800 mb-2">ℹ️ Lưu ý</h3>
                    <ul className="text-sm text-gray-600 space-y-1">
                        <li>• Thông báo hoạt động cả khi đóng app</li>
                        <li>• Bạn có thể tắt thông báo bất cứ lúc nào</li>
                        <li>• Test notifications sẽ gửi ngay lập tức</li>
                    </ul>
                </div>
            </div>
        </div>
    );
}
