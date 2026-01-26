import { MonthlyData } from '@/types/diary';
import { CalendarDaysIcon, ClockIcon, ChartBarIcon } from '@heroicons/react/24/outline';

interface MonthlyTabProps {
    data: MonthlyData;
}

export default function MonthlyTab({ data }: MonthlyTabProps) {
    const totalDays = data.daily_stats.length;
    const totalTasks = data.daily_stats.reduce((sum, day) => sum + day.completed_tasks_count, 0);
    const avgTasksPerDay = totalDays > 0 ? (totalTasks / totalDays).toFixed(1) : '0';

    return (
        <div className="flex flex-col h-full gap-6 overflow-y-auto">
            {/* Stats Summary */}
            <div className="grid grid-cols-2 gap-4">
                <div className="bg-white rounded-2xl p-4 shadow-sm border border-gray-100">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-orange-100 rounded-xl flex items-center justify-center">
                            <ClockIcon className="w-5 h-5 text-orange-600" />
                        </div>
                        <div>
                            <p className="text-xs text-gray-500">Total Hours</p>
                            <p className="text-lg font-bold text-gray-900">{data.total_duration_hours.toFixed(1)}h</p>
                        </div>
                    </div>
                </div>

                <div className="bg-white rounded-2xl p-4 shadow-sm border border-gray-100">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-blue-100 rounded-xl flex items-center justify-center">
                            <ChartBarIcon className="w-5 h-5 text-blue-600" />
                        </div>
                        <div>
                            <p className="text-xs text-gray-500">Avg Score</p>
                            <p className="text-lg font-bold text-gray-900">{data.average_monthly_score.toFixed(1)}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-white rounded-2xl p-4 shadow-sm border border-gray-100">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-green-100 rounded-xl flex items-center justify-center">
                            <CalendarDaysIcon className="w-5 h-5 text-green-600" />
                        </div>
                        <div>
                            <p className="text-xs text-gray-500">Active Days</p>
                            <p className="text-lg font-bold text-gray-900">{totalDays}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-white rounded-2xl p-4 shadow-sm border border-gray-100">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-purple-100 rounded-xl flex items-center justify-center">
                            <ChartBarIcon className="w-5 h-5 text-purple-600" />
                        </div>
                        <div>
                            <p className="text-xs text-gray-500">Avg Tasks/Day</p>
                            <p className="text-lg font-bold text-gray-900">{avgTasksPerDay}</p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Daily Activity Calendar */}
            <div className="bg-white rounded-2xl p-5 shadow-sm border border-gray-100">
                <h3 className="text-sm font-bold text-gray-700 mb-4">Monthly Activity</h3>
                <div className="grid grid-cols-7 gap-2">
                    {data.daily_stats.map((day) => {
                        const taskCount = day.completed_tasks_count;
                        const intensity = taskCount === 0 ? 'bg-gray-100' :
                            taskCount <= 2 ? 'bg-orange-200' :
                                taskCount <= 5 ? 'bg-orange-400' :
                                    'bg-orange-600';

                        const dayNumber = new Date(day.date).getDate();

                        return (
                            <div
                                key={day.date}
                                className={`aspect-square rounded-lg ${intensity} flex items-center justify-center relative group cursor-pointer hover:scale-110 transition-transform`}
                            >
                                <span className={`text-xs font-medium ${taskCount > 3 ? 'text-white' : 'text-gray-700'}`}>
                                    {dayNumber}
                                </span>

                                {/* Tooltip */}
                                <div className="absolute bottom-full mb-2 hidden group-hover:block bg-gray-900 text-white text-xs rounded-lg px-3 py-2 whitespace-nowrap z-10">
                                    <div className="text-center">
                                        <p className="font-semibold">{day.date}</p>
                                        <p className="text-gray-300">{taskCount} tasks</p>
                                    </div>
                                    <div className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-gray-900"></div>
                                </div>
                            </div>
                        );
                    })}
                </div>

                {/* Legend */}
                <div className="flex items-center justify-center gap-4 mt-6 text-xs text-gray-600">
                    <div className="flex items-center gap-2">
                        <div className="w-4 h-4 bg-gray-100 rounded"></div>
                        <span>None</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <div className="w-4 h-4 bg-orange-200 rounded"></div>
                        <span>1-2</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <div className="w-4 h-4 bg-orange-400 rounded"></div>
                        <span>3-5</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <div className="w-4 h-4 bg-orange-600 rounded"></div>
                        <span>6+</span>
                    </div>
                </div>
            </div>
        </div>
    );
}
