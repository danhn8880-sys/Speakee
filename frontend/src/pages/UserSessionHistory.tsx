import { useEffect, useState, useMemo, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useInfiniteQuery } from '@tanstack/react-query';
import BottomTabBar from '@/components/BottomTabBar';
import LoadingScreen from '@/components/LoadingScreen';
import { sessionApi, type Session } from '@/services/sessionService';
import { useInfiniteScroll } from '@/hooks/useInfiniteScroll';
import { InfiniteScrollSentinel } from '@/components/InfiniteScrollSentinel';

type ActivityItem = {
    id: string;
    title: string;
    subtitle: string;
    score?: number;
    scoreColor?: string;
    image?: string;
    date?: string; // ISO date string yyyy-mm-dd
    startTime?: string; // ISO datetime
    endTime?: string; // ISO datetime
    category?: string;
    tags?: string[];
    sessionId: number;
    scenarioId: number;
};
function ActivityCard({ item }: { item: ActivityItem }) {
    return (
        <div
            className="bg-white rounded-xl p-3 md:p-4 flex flex-col sm:flex-row items-start sm:items-center gap-3 border hover:shadow-md transition-shadow"
            style={{ borderColor: 'rgba(15,23,42,0.06)' }}
        >
            <div className="w-14 h-14 md:w-16 md:h-16 rounded-lg flex-shrink-0 flex items-center justify-center bg-gradient-to-b from-[#EFF6FF] to-[#E9F0FF] overflow-hidden">
                {item.image ? (
                    <img src={item.image} alt={item.title} className="w-full h-full object-cover" />
                ) : (
                    <svg width="36" height="36" viewBox="0 0 24 24" fill="none">
                        <path d="M5 20h14V8H5v12z" fill="#E6F0FF" />
                        <path d="M8 10h8v6H8z" fill="#C7E0FF" />
                    </svg>
                )}
            </div>

            <div className="flex-1 w-full">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between w-full">
                    <div className="flex-1">
                        <div className="font-semibold text-gray-900 text-base md:text-lg">{item.title}</div>
                        <div className="text-sm text-gray-500 mt-1">{item.subtitle}</div>
                        {item.startTime && (
                            <div className="flex items-center gap-2 mt-2 text-xs text-gray-400">
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-gray-100 rounded-full">
                                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                                    </svg>
                                    {new Date(item.startTime).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })}
                                </span>
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-50 text-blue-600 rounded-full">
                                    <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                                    </svg>
                                    {new Date(item.startTime).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
                                    {item.endTime && (
                                        <span className="text-gray-400">→ {new Date(item.endTime).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}</span>
                                    )}
                                </span>
                            </div>
                        )}
                    </div>

                    <div className="text-right flex-shrink-0 mt-3 sm:mt-0 sm:ml-4">
                        {item.score !== undefined && (
                            <div className={`font-bold ${item.scoreColor} flex items-center gap-2 justify-end`}>
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
                                    <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="1.5" opacity="0.15" />
                                    <circle cx="12" cy="12" r="6" stroke="currentColor" strokeWidth="1.5" fill="none" />
                                    <circle cx="12" cy="12" r="2" fill="currentColor" />
                                </svg>
                                <span>{item.score} / 100</span>
                            </div>
                        )}
                        <div className="mt-2">
                            <Link
                                to={`/feedback/${item.sessionId}`}
                                className="inline-block px-4 py-1 bg-black text-white rounded-full text-sm hover:bg-gray-800 transition-colors"
                            >
                                View
                            </Link>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

export default function HistoryPage() {
    useEffect(() => {
        document.title = 'Activity — History';
    }, []);

    const [customOpen, setCustomOpen] = useState(false);
    const customOptions = ['Tình huống A', 'Tình huống B', 'Tình huống C'];
    const [checked, setChecked] = useState<string[]>([]);
    const [datePickerOpen, setDatePickerOpen] = useState(false);
    const [granularity, setGranularity] = useState<'day' | 'month' | 'year'>('day');
    const [pickerValue, setPickerValue] = useState<string>(''); // yyyy-mm-dd or yyyy-mm or yyyy
    const [activeFilter, setActiveFilter] = useState<{ type: 'day' | 'month' | 'year', value: string } | null>(null);
    const [categoryFilter, setCategoryFilter] = useState<string>('All');

    // Fetch sessions from API with infinite query
    const {
        data,
        isLoading: sessionsLoading,
        fetchNextPage,
        hasNextPage,
        isFetchingNextPage,
    } = useInfiniteQuery({
        queryKey: ['sessions'],
        queryFn: ({ pageParam = 1 }) => sessionApi.getAll({ page: pageParam, limit: 12 }),
        getNextPageParam: (lastPage, allPages) => {
            const hasMore = Array.isArray(lastPage.data) && lastPage.data.length === 12;
            return hasMore ? allPages.length + 1 : undefined;
        },
        initialPageParam: 1,
        staleTime: 5 * 60 * 1000,
    });

    // Flatten all pages into single array
    const sessions: Session[] = useMemo(() => {
        if (!data?.pages) return [];
        return data.pages.flatMap(page =>
            page?.is_successful && Array.isArray(page.data) ? page.data : []
        );
    }, [data]);

    // Transform sessions into ActivityItems
    const activities: ActivityItem[] = useMemo(() => {
        console.log('Sessions Data:', sessions);

        if (sessions.length === 0) {
            return [];
        }

        return sessions.map((session: Session) => {
            // Safe date parsing with fallback
            let dateStr = '2025-01-01'; // fallback
            try {
                const date = new Date(session.start_time);
                if (!isNaN(date.getTime())) {
                    dateStr = date.toISOString().split('T')[0];
                }
            } catch (e) {
                console.warn('Invalid date for session', session.id, session.start_time);
            }

            // Calculate score color based on overall_score
            let scoreColor = 'text-gray-500';
            if (session.overall_score !== null && session.overall_score !== undefined) {
                if (session.overall_score >= 80) {
                    scoreColor = 'text-green-600';
                } else if (session.overall_score >= 60) {
                    scoreColor = 'text-orange-500';
                } else {
                    scoreColor = 'text-red-600';
                }
            }

            return {
                id: String(session.id),
                title: session.scenario?.title || 'Scenario',
                subtitle: session.scenario?.user_role || 'User',
                score: session.overall_score !== null ? session.overall_score : undefined,
                scoreColor,
                image: session.scenario?.img_url || '/images/hotrodongnghiep.jpg',
                date: dateStr,
                startTime: session.start_time,
                endTime: session.end_time || undefined,
                category: 'General',
                tags: [],
                sessionId: session.id,
                scenarioId: session.scenario_id,
            };
        }).sort((a, b) => {
            // Sort by date descending (newest first)
            const dateA = new Date(a.date || 0);
            const dateB = new Date(b.date || 0);
            return dateB.getTime() - dateA.getTime();
        });
    }, [sessions]);

    // Apply filters
    const filteredActivities = useMemo(() => {
        let filtered = activities;

        // Category filter
        if (categoryFilter !== 'All') {
            filtered = filtered.filter(a => a.category === categoryFilter);
        }

        // Custom scenario filter (tags)
        if (checked.length > 0) {
            filtered = filtered.filter(a =>
                a.tags?.some(tag => checked.includes(tag))
            );
        }

        // Date filter
        if (activeFilter) {
            filtered = filtered.filter(a => {
                if (!a.date) return false;
                if (activeFilter.type === 'day') {
                    return a.date === activeFilter.value;
                }
                if (activeFilter.type === 'month') {
                    return a.date.startsWith(activeFilter.value);
                }
                if (activeFilter.type === 'year') {
                    return a.date.startsWith(activeFilter.value);
                }
                return true;
            });
        }

        return filtered;
    }, [activities, categoryFilter, checked, activeFilter]);

    const toggleChecked = (label: string) => {
        setChecked((prev) =>
            prev.includes(label) ? prev.filter((p) => p !== label) : [...prev, label]
        );
    };

    const applyDateFilter = () => {
        if (!pickerValue) return;
        setActiveFilter({ type: granularity, value: pickerValue });
        setDatePickerOpen(false);
    };

    const clearDateFilter = () => {
        setActiveFilter(null);
        setPickerValue('');
    };

    // Setup infinite scroll
    const handleLoadMore = useCallback(() => {
        if (hasNextPage && !isFetchingNextPage) {
            fetchNextPage();
        }
    }, [hasNextPage, isFetchingNextPage, fetchNextPage]);

    const sentinelRef = useInfiniteScroll({
        hasMore: !!hasNextPage,
        isLoading: isFetchingNextPage,
        onLoadMore: handleLoadMore,
    });

    const isLoading = sessionsLoading;

    return (
        <div className="min-h-screen bg-primary-50 pb-28">
            <div className="max-w-3xl md:max-w-4xl lg:max-w-5xl mx-auto pt-8 px-4 md:px-6">
                <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                        {/* <button
                            onClick={() => navigate('/')}
                            className="p-2 rounded-full hover:bg-gray-100 transition-colors"
                            aria-label="Back to home"
                        >
                            <svg className="w-6 h-6 text-gray-700" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
                            </svg>
                        </button> */}
                        <h1 className="text-2xl md:text-3xl font-bold">History</h1>
                    </div>
                    <div className="flex items-center gap-3 relative">
                        <div className="flex flex-col items-center">
                            <button
                                onClick={() => setDatePickerOpen((s) => !s)}
                                className="p-2 rounded-full hover:bg-gray-100"
                                aria-label="Open date picker"
                            >
                                <svg className="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                                </svg>
                            </button>
                            <div className="text-xs text-gray-500 mt-1">{activeFilter ? (() => {
                                try {
                                    if (activeFilter.type === 'day') {
                                        const d = new Date(activeFilter.value);
                                        return !isNaN(d.getTime()) ? d.toLocaleDateString('vi-VN', { day: 'numeric', month: 'short', year: 'numeric' }) : activeFilter.value;
                                    } else if (activeFilter.type === 'month') {
                                        const d = new Date(activeFilter.value + '-01');
                                        return !isNaN(d.getTime()) ? d.toLocaleDateString('vi-VN', { month: 'long', year: 'numeric' }) : activeFilter.value;
                                    } else {
                                        return `${activeFilter.value}`;
                                    }
                                } catch (e) {
                                    return activeFilter.value;
                                }
                            })() : 'Tất cả'}</div>

                            {datePickerOpen && (
                                <div className="absolute right-0 mt-12 w-64 bg-white border rounded-lg shadow-md p-3 z-30">
                                    <div className="mb-2 text-sm font-medium">Lọc theo</div>
                                    <div className="flex items-center gap-2 mb-3">
                                        <label className={`px-2 py-1 rounded ${granularity === 'day' ? 'bg-primary-100' : ''}`}>
                                            <input type="radio" name="gran" checked={granularity === 'day'} onChange={() => setGranularity('day')} /> Ngày
                                        </label>
                                        <label className={`px-2 py-1 rounded ${granularity === 'month' ? 'bg-primary-100' : ''}`}>
                                            <input type="radio" name="gran" checked={granularity === 'month'} onChange={() => setGranularity('month')} /> Tháng
                                        </label>
                                        <label className={`px-2 py-1 rounded ${granularity === 'year' ? 'bg-primary-100' : ''}`}>
                                            <input type="radio" name="gran" checked={granularity === 'year'} onChange={() => setGranularity('year')} /> Năm
                                        </label>
                                    </div>

                                    <div className="mb-3">
                                        {granularity === 'day' && (
                                            <input type="date" className="w-full p-2 border rounded" value={pickerValue} onChange={(e) => setPickerValue(e.target.value)} />
                                        )}
                                        {granularity === 'month' && (
                                            <input type="month" className="w-full p-2 border rounded" value={pickerValue} onChange={(e) => setPickerValue(e.target.value)} />
                                        )}
                                        {granularity === 'year' && (
                                            <select className="w-full p-2 border rounded" value={pickerValue} onChange={(e) => setPickerValue(e.target.value)}>
                                                <option value="">Chọn năm</option>
                                                {Array.from({ length: 6 }).map((_, i) => {
                                                    const y = 2025 - i;
                                                    return <option key={y} value={`${y}`}>{y}</option>
                                                })}
                                            </select>
                                        )}
                                    </div>

                                    <div className="flex justify-between gap-2">
                                        <button onClick={clearDateFilter} className="flex-1 px-3 py-1 border rounded">Xóa</button>
                                        <button onClick={applyDateFilter} className="flex-1 px-3 py-1 bg-primary-500 text-white rounded">Áp dụng</button>
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>
                </div>

                <div className="flex items-center gap-3 mb-4 flex-wrap">
                    {['All', 'Grab Support', 'Interview', 'Staff - Boss', 'Colleague'].map((category) => (
                        <button
                            key={category}
                            onClick={() => setCategoryFilter(category)}
                            className={`px-3 py-1 rounded-full text-sm transition-colors ${categoryFilter === category
                                ? 'bg-primary-600 text-white'
                                : 'bg-gray-100 hover:bg-gray-200'
                                }`}
                        >
                            {category}
                        </button>
                    ))}
                    <div className="relative">
                        <button
                            onClick={() => setCustomOpen((s) => !s)}
                            aria-expanded={customOpen}
                            className="bg-gray-100 px-3 py-1 rounded-full text-sm flex items-center gap-2"
                        >
                            Custom scenario
                            <svg
                                className={`w-3 h-3 transition-transform ${customOpen ? 'rotate-180' : ''}`}
                                viewBox="0 0 20 20"
                                fill="currentColor"
                            >
                                <path d="M5.23 7.21a.75.75 0 011.06.02L10 10.94l3.71-3.71a.75.75 0 111.06 1.06l-4.24 4.24a.75.75 0 01-1.06 0L5.21 8.27a.75.75 0 01.02-1.06z" />
                            </svg>
                        </button>

                        {customOpen && (
                            <div className="absolute right-0 md:left-0 mt-2 w-56 bg-white border rounded-lg shadow-md p-2 z-20">
                                {customOptions.map((opt) => (
                                    <label key={opt} className="flex items-center gap-2 p-2 rounded hover:bg-gray-50">
                                        <input
                                            type="checkbox"
                                            checked={checked.includes(opt)}
                                            onChange={() => toggleChecked(opt)}
                                            className="w-4 h-4 rounded text-primary-600"
                                        />
                                        <span className="text-sm text-gray-700">{opt}</span>
                                    </label>
                                ))}
                            </div>
                        )}
                    </div>
                </div>

                {isLoading ? (
                    <div className="py-12">
                        <LoadingScreen />
                    </div>
                ) : filteredActivities.length > 0 ? (
                    <>
                        <div className="space-y-4">
                            {filteredActivities.map((activity) => (
                                <ActivityCard key={activity.id} item={activity} />
                            ))}
                        </div>

                        <InfiniteScrollSentinel
                            sentinelRef={sentinelRef}
                            isLoading={isFetchingNextPage}
                            hasMore={!!hasNextPage}
                        />
                    </>
                ) : (
                    <div className="text-center py-12 text-gray-500">
                        <p className="text-lg font-medium">Không có lịch sử nào</p>
                        <p className="text-sm mt-2">Bắt đầu thực hành với các kịch bản để xem lịch sử tại đây</p>
                    </div>
                )}
            </div>

            <BottomTabBar isVisible={true} />
        </div>
    );
}
