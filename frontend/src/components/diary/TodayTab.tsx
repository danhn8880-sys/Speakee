// src/components/diary/TodayTab.tsx
import React from 'react';
import { ClockIcon, FireIcon, TrophyIcon } from '@heroicons/react/24/solid';
import { DailyData } from '../../types/diary'; // Import đúng Type

interface TodayTabProps {
    data: DailyData;
}

export default function TodayTab({ data }: TodayTabProps) {
    const GOAL = 5;
    const progress = Math.min(100, (data.total_tasks_count / GOAL) * 100);
    const offset = 283 - (283 * progress) / 100;

    return (
        <div className="flex flex-col md:grid md:grid-cols-[400px_1fr] md:gap-8 overflow-hidden animate-fadeIn h-full">
            {/* CỘT TRÁI: STATS */}
            <div className="flex flex-col gap-4 flex-shrink-0 md:h-full md:overflow-hidden">
                <div className="bg-white rounded-2xl p-6 border border-gray-100 shadow-sm flex flex-col h-full">
                    <div className="flex flex-col h-full justify-between">
                        {/* Vòng tròn tiến độ */}
                        <div className="flex flex-col items-center justify-center relative flex-1">
                            <h2 className="absolute top-0 w-full text-center text-xs font-bold text-gray-400 uppercase tracking-widest">Daily Goal</h2>
                            <div className="relative w-40 h-40 md:w-48 md:h-48 mt-6 md:mt-0">
                                <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
                                    <circle cx="50" cy="50" r="45" stroke="#f3f4f6" strokeWidth="8" fill="transparent" />
                                    <circle cx="50" cy="50" r="45" stroke="url(#gradient)" strokeWidth="8" fill="transparent" strokeDasharray="283" strokeDashoffset={offset} strokeLinecap="round" />
                                    <defs><linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stopColor="#f97316" /><stop offset="100%" stopColor="#ec4899" /></linearGradient></defs>
                                </svg>
                                <div className="absolute top-0 left-0 w-full h-full flex flex-col items-center justify-center">
                                    <span className="text-5xl font-extrabold text-gray-900">{data.total_tasks_count}</span>
                                </div>
                            </div>
                            <p className="mt-7 text-center text-sm font-bold text-gray-500">Mission: Complete 5 tasks!</p>
                        </div>

                        {/* Thẻ thông tin nhỏ - chỉ còn time, xoá streak*/}
                        <div className="w-full mt-4 flex-shrink-0">
                            <div className="bg-purple-50 p-4 rounded-2xl flex flex-col justify-center items-center gap-1 border border-purple-100 w-full">
                                <div className="p-2 bg-purple-100 rounded-full mb-1"><ClockIcon className="w-5 h-5 text-purple-600" /></div>
                                <span className="text-[10px] text-gray-500 uppercase font-bold">Time</span>
                                <span className="text-2xl font-bold text-gray-800">{Math.round(data.total_duration_minutes)}m</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* CỘT PHẢI: LIST BÀI HỌC */}
            <div className="bg-white rounded-2xl p-4 border border-gray-100 shadow-sm flex flex-col h-full overflow-hidden mt-4 md:mt-0">
                <h2 className="text-sm font-bold text-gray-900 mb-3 flex items-center gap-2 flex-shrink-0">
                    <TrophyIcon className="hidden md:block w-4 h-4 text-yellow-500" />
                    Today's Sessions
                </h2>
                <div className="space-y-3 overflow-y-auto custom-scroll flex-1 pr-1 overscroll-none">
                    {data.sessions.length > 0 ? (
                        data.sessions.map((session) => (
                            <div key={session.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-xl md:border md:border-transparent md:hover:border-gray-200 md:hover:bg-white md:transition-all">
                                <div className="flex items-center gap-3">
                                    <div className="w-10 h-10 rounded-full bg-white flex items-center justify-center shadow-sm text-lg border border-gray-100">🎓</div>
                                    <div>
                                        <h3 className="text-sm font-bold text-gray-900">{session.scenario_name}</h3>
                                        <p className="text-xs text-gray-500 flex items-center gap-1">
                                            <ClockIcon className="w-3 h-3" />
                                            {new Date(session.start_time).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}
                                            {' • '}{Math.round(session.duration)}m
                                        </p>
                                    </div>
                                </div>
                                <div className="flex flex-col items-end gap-1">
                                    <span className="text-xs font-bold text-gray-700">
                                        {session.completed_tasks_count}/{session.total_tasks_count} tasks
                                    </span>
                                    <div className="w-16 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                                        <div className="h-full bg-green-500 rounded-full" style={{ width: `${(session.completed_tasks_count / Math.max(session.total_tasks_count, 1)) * 100}%` }}></div>
                                    </div>
                                </div>
                            </div>
                        ))
                    ) : (
                        <div className="flex flex-col items-center justify-center h-40 text-gray-400 text-sm">
                            <p>No sessions yet today.</p>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}