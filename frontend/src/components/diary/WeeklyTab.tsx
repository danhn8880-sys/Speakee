// src/components/diary/WeeklyTab.tsx
import React from 'react';
import { WeeklyData } from '../../types/diary';

interface WeeklyTabProps {
    data: WeeklyData;
}

export default function WeeklyTab({ data }: WeeklyTabProps) {
    return (
        <div className="flex flex-col gap-4 overflow-hidden animate-fadeIn md:grid md:grid-cols-[1fr_450px] md:gap-6 h-full">
            {/* LEFT: CHART SECTION */}
            <section className="bg-white rounded-2xl p-4 border border-gray-100 shadow-sm flex flex-col h-full">
                <div className="flex items-center justify-between mb-4 flex-shrink-0">
                    <h2 className="text-sm font-bold text-gray-900">Weekly Tasks</h2>
                    <span className="text-xs font-bold text-gray-400 bg-gray-50 px-3 py-1 rounded-full whitespace-nowrap">
                        {data.week_start} - {data.week_end}
                    </span>
                </div>
                <div className="flex-1 flex flex-col justify-center gap-4 md:justify-between md:gap-0 md:py-4 px-2 overflow-y-auto custom-scroll">
                    {data.daily_stats.length > 0 ? data.daily_stats.map((stat, index) => {
                        const percent = Math.min(100, (stat.task_count / 5) * 100);
                        return (
                            <div key={index} className="flex items-center gap-3 w-full">
                                <span className="w-8 text-[10px] font-bold text-gray-400 uppercase text-right">{stat.day_name}</span>
                                <div className="flex-1 h-3 md:h-5 bg-gray-100 rounded-full overflow-hidden relative group">
                                    <div className="h-full bg-gradient-to-r from-purple-400 to-indigo-500 rounded-full transition-all duration-1000 ease-out relative" style={{ width: `${percent}%` }}>
                                        <div className="absolute top-0 right-0 h-full w-full bg-gradient-to-b from-white/20 to-transparent" />
                                    </div>
                                </div>
                                <span className="w-8 text-xs font-bold text-indigo-600 text-left">{stat.task_count}/5</span>
                            </div>
                        )
                    }) : (
                        <div className="text-center text-gray-400 text-xs">No activity this week</div>
                    )}
                </div>
            </section>

            {/* RIGHT: DETAILED SCORES LIST */}
            <section className="bg-white rounded-2xl border border-gray-100 shadow-sm flex-1 flex flex-col overflow-hidden h-full">
                <div className="p-4 md:p-3 md:border-b md:border-gray-50 flex-shrink-0 flex justify-between items-center">
                    <h2 className="text-sm font-bold text-gray-900">Scores</h2>
                    <span className="text-xs font-bold text-orange-500 bg-orange-50 px-2 py-0.5 rounded-md">Average: {data.average_overall_week}</span>
                </div>
                
                {/* Phần bảng điểm: Thêm overflow-x-auto để trượt ngang nếu màn hình nhỏ */}
                <div className="overflow-auto custom-scroll flex-1 relative overscroll-none">
                    <table className="w-full text-left border-collapse min-w-[350px]">
                        <thead className="text-[9px] text-gray-400 font-bold uppercase tracking-wider sticky top-0 bg-white z-10 shadow-sm">
                            <tr>
                                <th className="p-3 whitespace-nowrap">Date</th>
                                <th className="p-2 text-center" title="Fluency">Fluency</th>
                                <th className="p-2 text-center" title="Vocabulary">Vocab</th>
                                <th className="p-2 text-center" title="Pronunciation">Pronun</th>
                                <th className="p-2 text-center" title="Accuracy">Accur</th>
                                <th className="p-3 text-center" title="Overall Score">Overall</th>
                            </tr>
                        </thead>
                        <tbody className="text-xs">
                            {data.daily_stats.map((stat, idx) => (
                                <tr key={idx} className="hover:bg-gray-50 border-b border-gray-50 last:border-0 transition-colors">
                                    <td className="p-3">
                                        <div className="flex flex-col">
                                            <span className="text-[9px] text-gray-400 font-bold uppercase">{stat.day_name}</span>
                                            <span className="text-sm font-bold text-gray-900 whitespace-nowrap">{stat.date.split('-').slice(1).reverse().join('/')}</span>
                                        </div>
                                    </td>
                                    {/* Các cột điểm chi tiết */}
                                    <td className="p-2 text-center font-medium text-gray-600">{stat.fluency}</td>
                                    <td className="p-2 text-center font-medium text-gray-600">{stat.vocabulary}</td>
                                    <td className="p-2 text-center font-medium text-gray-600">{stat.pronunciation}</td>
                                    <td className="p-2 text-center font-medium text-gray-600">{stat.accuracy}</td>
                                    
                                    <td className="p-3 text-center">
                                        <span className={`font-bold px-2 py-1 rounded-full text-[10px] 
                                            ${stat.overall > 0 ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-400'}`}>
                                            {stat.overall}
                                        </span>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </section>
        </div>
    );
}