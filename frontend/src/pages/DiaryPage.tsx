import { useState, useEffect } from 'react';
import axiosClient from '@/services/AxiosClient';

// Set page title
const usePageTitle = () => {
  useEffect(() => {
    document.title = 'Nhật ký - Speakee';
    return () => { document.title = 'Speakee'; };
  }, []);
};

import { ApiResponse, DailyData, WeeklyData, MonthlyData, StreakResponse } from '@/types/diary';
import StreakTab from '@/components/diary/StreakTab';
import TodayTab from '@/components/diary/TodayTab';
import WeeklyTab from '@/components/diary/WeeklyTab';
import MonthlyTab from '@/components/diary/MonthlyTab';

const getEmptyDailyData = (date: string): DailyData => ({
    date,
    total_tasks_count: 0,
    total_duration_minutes: 0,
    sessions: []
});

const getEmptyWeeklyData = (start: string, end: string): WeeklyData => ({
    week_start: start,
    week_end: end,
    total_tasks_week: 0,
    average_overall_week: 0,
    daily_stats: []
});

const getEmptyMonthlyData = (): MonthlyData => ({
    daily_stats: [],
    total_duration_hours: 0,
    average_monthly_score: 0,
    active_days: 0
});

export default function DiaryPage() {
    usePageTitle();
    const [activeTab, setActiveTab] = useState<'today' | 'weekly' | 'monthly' | 'streak'>('today');
    const [loading, setLoading] = useState(true);

    const [weeklyData, setWeeklyData] = useState<WeeklyData | null>(null);
    const [dailyData, setDailyData] = useState<DailyData | null>(null);
    const [monthlyData, setMonthlyData] = useState<MonthlyData | null>(null);

    // Đổi tên state để phản ánh đúng ý nghĩa: Tổng số ngày tích lũy
    const [totalDays, setTotalDays] = useState<number>(0);

    useEffect(() => {
        const fetchData = async () => {
            setLoading(true);
            const now = new Date();
            const dateString = now.toISOString().split('T')[0];
            const currentMonth = now.getMonth() + 1;
            const currentYear = now.getFullYear();

            const pWeekly = axiosClient.get<ApiResponse<WeeklyData>>('/tracking/weekly/summary', {
                params: { date: dateString }
            }).then(res => {
                if (res.data.is_successful) setWeeklyData(res.data.data);
            }).catch(err => {
                if (err.response?.status === 404) {
                    setWeeklyData(getEmptyWeeklyData('N/A', 'N/A'));
                }
            });

            const pDaily = axiosClient.get<ApiResponse<DailyData>>('/tracking/daily/summary', {
                params: { date: dateString }
            }).then(res => {
                if (res.data.is_successful) setDailyData(res.data.data);
            }).catch(err => {
                if (err.response?.status === 404) {
                    setDailyData(getEmptyDailyData(dateString));
                }
            });

            // Gọi API lấy tổng số ngày (Giả định API này trả về số ngày tích lũy)
            const pTotalDays = axiosClient.get<StreakResponse>('/tracking/streak', {
                params: { month: currentMonth, year: currentYear }
            }).then(res => {
                const val = (res.data as any).streak_count;
                if (typeof val === 'number') setTotalDays(val);
                else if (res.data.streak_count) setTotalDays(res.data.streak_count);
            }).catch(err => {
                if (err.response?.status === 404) setTotalDays(0);
            });

            const pMonthly = axiosClient.get<ApiResponse<MonthlyData>>('/tracking/monthly/summary', {
                params: { month: currentMonth, year: currentYear }
            }).then(res => {
                if (res.data.is_successful) setMonthlyData(res.data.data);
            }).catch(err => {
                if (err.response?.status === 404) {
                    setMonthlyData(getEmptyMonthlyData());
                }
            });

            await Promise.allSettled([pWeekly, pDaily, pTotalDays, pMonthly]);
            setLoading(false);
        };

        fetchData();
    }, []);

    return (
        <div className="w-full h-full bg-transparent flex items-center justify-center p-0 md:p-6">
            <div className="w-full max-w-md bg-white rounded-3xl border border-white/40 flex flex-col max-h-full overflow-hidden 
                          md:w-full md:max-w-none md:h-full md:flex md:flex-col md:gap-0 md:shadow-2xl md:bg-white md:border-none md:rounded-2xl">

                {/* 2. MAIN CONTENT */}
                <div className="flex flex-col h-full overflow-hidden relative">
                    <header className="px-5 py-5 bg-white md:bg-white md:border-b md:border-gray-50 rounded-t-3xl md:rounded-none text-center md:text-left flex-shrink-0 flex items-center justify-between">
                        <div>
                            <h1 className="text-xl font-bold text-gray-900">Diary Insights</h1>
                            <p className="hidden md:block text-xs text-gray-400 font-medium">Tracking your daily progress</p>
                        </div>
                        <div className="hidden md:flex bg-gray-100 p-1 rounded-lg">
                            {(['today', 'weekly', 'monthly', 'streak'] as const).map((tab) => (
                                <button key={tab} onClick={() => setActiveTab(tab)}
                                    className={`px-6 py-2 text-xs font-bold rounded-md capitalize transition-all ${activeTab === tab ? 'bg-orange-500 text-white shadow-md' : 'text-gray-500 hover:text-orange-600 hover:bg-white'}`}>
                                    {tab}
                                </button>
                            ))}
                        </div>
                    </header>

                    <div className="px-5 pb-5 md:p-8 md:bg-[#FAFAFA] flex-1 overflow-hidden flex flex-col h-full">
                        <div className="md:hidden bg-gray-100 p-1 rounded-full flex flex-shrink-0 mb-4">
                            {(['today', 'weekly', 'monthly', 'streak'] as const).map((tab) => (
                                <button key={tab} onClick={() => setActiveTab(tab)}
                                    className={`flex-1 py-2 text-sm font-bold rounded-full capitalize transition-all duration-200 ${activeTab === tab ? 'bg-gradient-to-r from-orange-500 to-pink-500 text-white shadow-md' : 'text-gray-500 hover:text-gray-700'}`}>
                                    {tab}
                                </button>
                            ))}
                        </div>

                        {loading && (
                            <div className="flex-1 flex flex-col items-center justify-center text-gray-400 gap-3">
                                <div className="w-8 h-8 border-4 border-orange-500 border-t-transparent rounded-full animate-spin"></div>
                                <p className="text-xs">Loading data...</p>
                            </div>
                        )}

                        {!loading && (
                            <>
                                {activeTab === 'today' && dailyData && (
                                    <TodayTab data={dailyData} />
                                )}

                                {activeTab === 'weekly' && weeklyData && (
                                    <WeeklyTab data={weeklyData} />
                                )}

                                {activeTab === 'monthly' && monthlyData && (
                                    <MonthlyTab data={monthlyData} />
                                )}

                                {activeTab === 'streak' && (
                                    <StreakTab currentDays={totalDays} />
                                )}
                            </>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}