import { useState, useMemo } from 'react';
// eslint-disable-next-line @typescript-eslint/no-unused-vars
import {
  CalendarDaysIcon,
  ClockIcon,
  FireIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  TrophyIcon,
  ChartBarIcon,
  CheckCircleIcon,
  PlayCircleIcon
} from '@heroicons/react/24/solid';
import { useMonthlyTracking, useMonthlyStreak } from '@/hooks/useTracking';

// 1. STYLES & ANIMATIONS
const gameStyles = `
  /* Animation Rồng */
  @keyframes dragonFloat { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-10px); } }
  @keyframes babyBounce { 0%, 100% { transform: translateY(0) scale(1); } 50% { transform: translateY(-8px) scale(1.05); } }
  @keyframes flapLeft { 0%, 100% { transform: rotate(10deg); } 50% { transform: rotate(-10deg); } }
  @keyframes flapRight { 0%, 100% { transform: rotate(-10deg); } 50% { transform: rotate(10deg); } }
  @keyframes fireBlast { 
    0% { transform: translate(0,0) scale(0.2); opacity: 0; } 
    15% { opacity: 1; } 
    100% { transform: translate(50px, -30px) scale(3.0); opacity: 0; } 
  }
  @keyframes spinRays { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
  @keyframes confettiFall { 
    0% { transform: translateY(-20px) rotate(0deg); opacity: 1; } 
    100% { transform: translateY(180px) rotate(360deg); opacity: 0; } 
  }
  @keyframes crownBounce { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }

  .anim-float { animation: dragonFloat 3.5s ease-in-out infinite; }
  .anim-bounce { animation: babyBounce 1.5s ease-in-out infinite; }
  .wing-l { animation: flapLeft 0.8s ease-in-out infinite; transform-origin: 65px 115px; } 
  .wing-r { animation: flapRight 0.8s ease-in-out infinite; transform-origin: 135px 115px; }
  .fire-particle { animation: fireBlast 1s ease-out infinite; transform-origin: center; }
  .rays-spin { animation: spinRays 10s linear infinite; transform-origin: center; }
  .confetti-p { animation: confettiFall 2.5s linear infinite; }
  .crown-anim { animation: crownBounce 2s ease-in-out infinite; }

  /* Scrollbar Tinh tế */
  .custom-scroll::-webkit-scrollbar { width: 4px; }
  .custom-scroll::-webkit-scrollbar-track { background: transparent; }
  .custom-scroll::-webkit-scrollbar-thumb { background-color: #e5e7eb; border-radius: 10px; }
  .custom-scroll:hover::-webkit-scrollbar-thumb { background-color: #d1d5db; }
`;

// 2. DATA CONSTANTS & HELPERS
const DAILY_TARGET_TASKS = 5;
const GOAL_DAYS = 20;

const TODAY_ACTIVITIES = [
  { id: 101, time: '09:30 AM', title: 'Daily Conversation', score: 8.5, duration: '15m', completedTasks: 2, totalTasks: 3 },
  { id: 102, time: '10:15 AM', title: 'Ordering Coffee', score: 9.0, duration: '20m', completedTasks: 3, totalTasks: 4 },
  { id: 103, time: '02:00 PM', title: 'Job Interview', score: 8.0, duration: '10m', completedTasks: 1, totalTasks: 3 },
  { id: 104, time: '04:00 PM', title: 'Asking Directions', score: 9.5, duration: '12m', completedTasks: 3, totalTasks: 3 },
  { id: 105, time: '08:00 PM', title: 'Night Routine', score: 8.8, duration: '15m', completedTasks: 2, totalTasks: 5 },
];
const TODAY_COMPLETED_TASKS = TODAY_ACTIVITIES.reduce((acc, item) => acc + item.completedTasks, 0);

const AVAILABLE_WEEKS = [
  { label: 'Feb 04 - Feb 10', id: 0 },
  { label: 'Jan 28 - Feb 03', id: 1 },
  { label: 'Jan 21 - Jan 27', id: 2 },
  { label: 'Jan 14 - Jan 20', id: 3 },
];

const getWeeklyData = (weekId: number) => {
  const baseTask = weekId === 0 ? 5 : weekId === 1 ? 4 : 3;
  const chartData = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((day, i) => ({
    day,
    value: Math.max(1, Math.min(8, baseTask + (i % 3) - (weekId % 2)))
  }));

  const scoresData = Array.from({ length: 7 }, (_, i) => {
    const dateNum = 10 - (weekId * 7) - i;
    const displayDate = dateNum > 0 ? dateNum : 30 + dateNum;
    const month = dateNum > 0 ? 'Feb' : 'Jan';

    return {
      id: i,
      date: `${month} ${displayDate < 10 ? '0' + displayDate : displayDate}`,
      day: `${displayDate < 10 ? '0' + displayDate : displayDate}`,
      month: month,
      score: (80 + (i * 2) - (weekId * 5)) / 10,
      fluency: (75 + (i * 2)) / 10,
      pronunciation: (80 - i) / 10,
      accuracy: (90 - (weekId * 2)) / 10
    };
  });

  return { chartData, scoresData };
};

// 3. ASSET: DRAGON EVOLUTION
const MascotDragon = ({ stage }: { stage: string }) => {
  const C = {
    skin: "#22c55e", skinDark: "#15803d", belly: "#fde047",
    horn: "#f97316", wing: "#86efac", blush: "#f472b6",
    gold: "#f59e0b", rays: "#fef3c7"
  };

  // --- Tăng kích thước SVG cho phù hợp với khung 400px ---
  if (stage === 'egg' || stage === 'cracking') {
    return (
      <div className="w-48 h-48 relative flex items-center justify-center mt-12">
        <svg viewBox="0 0 100 120" className={`w-full h-full drop-shadow-xl ${stage === 'cracking' ? 'animate-pulse' : ''}`}>
          <path d="M50 10 C 20 10, 10 40, 10 70 C 10 105, 30 115, 50 115 C 70 115, 90 105, 90 70 C 90 40, 80 10, 50 10 Z" fill="#ffffff" stroke={C.skin} strokeWidth="3" />
          <circle cx="35" cy="50" r="8" fill={C.wing} /> <circle cx="65" cy="80" r="10" fill={C.wing} /> <circle cx="40" cy="90" r="5" fill={C.wing} />
          {stage === 'cracking' && <path d="M50 20 L 40 40 L 55 50 L 40 65 L 50 75" stroke="#f59e0b" strokeWidth="3" fill="none" strokeLinecap="round" />}
        </svg>
      </div>
    )
  }

  if (stage === 'baby') {
    return (
      <div className="w-56 h-56 relative anim-bounce flex items-center justify-center mt-20">
        <svg viewBox="0 0 200 200" className="w-full h-full overflow-visible drop-shadow-lg">
          <path d="M60 110 Q 40 90 55 80" fill={C.wing} stroke={C.skinDark} strokeWidth="2" />
          <path d="M140 110 Q 160 90 145 80" fill={C.wing} stroke={C.skinDark} strokeWidth="2" />
          <ellipse cx="100" cy="130" rx="45" ry="40" fill={C.skin} stroke={C.skinDark} strokeWidth="3" />
          <ellipse cx="100" cy="135" rx="25" ry="25" fill={C.belly} />
          <circle cx="100" cy="80" r="40" fill={C.skin} stroke={C.skinDark} strokeWidth="3" />
          <g transform="translate(100, 80)">
            <circle cx="-15" cy="0" r="5" fill="#1e293b" /> <circle cx="15" cy="0" r="5" fill="#1e293b" />
            <circle cx="-20" cy="10" r="4" fill={C.blush} opacity="0.6" /> <circle cx="20" cy="10" r="4" fill={C.blush} opacity="0.6" />
            <path d="M-5 5 Q 0 8 5 5" stroke={C.skinDark} strokeWidth="2" fill="none" strokeLinecap="round" />
          </g>
        </svg>
      </div>
    )
  }

  // --- Tăng kích thước SVG cho phù hợp với khung 400px ---

  if (stage === 'egg' || stage === 'cracking') {
    return (
      <div className="w-48 h-48 relative flex items-center justify-center mt-12">
        <svg viewBox="0 0 100 120" className={`w-full h-full drop-shadow-xl ${stage === 'cracking' ? 'animate-pulse' : ''}`}>
          <path d="M50 10 C 20 10, 10 40, 10 70 C 10 105, 30 115, 50 115 C 70 115, 90 105, 90 70 C 90 40, 80 10, 50 10 Z" fill="#ffffff" stroke={C.skin} strokeWidth="3" />
          <circle cx="35" cy="50" r="8" fill={C.wing} /> <circle cx="65" cy="80" r="10" fill={C.wing} /> <circle cx="40" cy="90" r="5" fill={C.wing} />
          {stage === 'cracking' && <path d="M50 20 L 40 40 L 55 50 L 40 65 L 50 75" stroke="#f59e0b" strokeWidth="3" fill="none" strokeLinecap="round" />}
        </svg>
      </div>
    )
  }

  if (stage === 'baby') {
    return (
      <div className="w-56 h-56 relative anim-bounce flex items-center justify-center mt-20">
        <svg viewBox="0 0 200 200" className="w-full h-full overflow-visible drop-shadow-lg">
          <path d="M60 110 Q 40 90 55 80" fill={C.wing} stroke={C.skinDark} strokeWidth="2" />
          <path d="M140 110 Q 160 90 145 80" fill={C.wing} stroke={C.skinDark} strokeWidth="2" />
          <ellipse cx="100" cy="130" rx="45" ry="40" fill={C.skin} stroke={C.skinDark} strokeWidth="3" />
          <ellipse cx="100" cy="135" rx="25" ry="25" fill={C.belly} />
          <circle cx="100" cy="80" r="40" fill={C.skin} stroke={C.skinDark} strokeWidth="3" />
          <g transform="translate(100, 80)">
            <circle cx="-15" cy="0" r="5" fill="#1e293b" /> <circle cx="15" cy="0" r="5" fill="#1e293b" />
            <circle cx="-20" cy="10" r="4" fill={C.blush} opacity="0.6" /> <circle cx="20" cy="10" r="4" fill={C.blush} opacity="0.6" />
            <path d="M-5 5 Q 0 8 5 5" stroke={C.skinDark} strokeWidth="2" fill="none" strokeLinecap="round" />
          </g>
        </svg>
      </div>
    )
  }

  if (stage === 'teen') {
    return (
      <div className="w-64 h-64 relative anim-float flex items-center justify-center md:mt-20 mt-7">
        <svg viewBox="0 0 200 200" className="w-full h-full overflow-visible drop-shadow-xl">
          <g className="wing-l"><path d="M65 115 Q 20 80 30 130 Z" fill={C.wing} stroke={C.skinDark} strokeWidth="2" /></g>
          <g className="wing-r"><path d="M135 115 Q 180 80 170 130 Z" fill={C.wing} stroke={C.skinDark} strokeWidth="2" /></g>
          <ellipse cx="100" cy="135" rx="45" ry="50" fill={C.skin} stroke={C.skinDark} strokeWidth="3" />
          <path d="M82 115 Q 100 185 118 115" fill={C.belly} />
          <circle cx="100" cy="85" r="45" fill={C.skin} stroke={C.skinDark} strokeWidth="3" />
          <path d="M75 55 L 70 45 L 85 50 Z" fill={C.horn} stroke={C.skinDark} strokeWidth="2" />
          <path d="M125 55 L 130 45 L 115 50 Z" fill={C.horn} stroke={C.skinDark} strokeWidth="2" />
          <g transform="translate(100, 85)">
            <circle cx="-14" cy="0" r="5" fill="#1e293b" /> <circle cx="14" cy="0" r="5" fill="#1e293b" />
            <path d="M-5 5 Q 0 10 5 5" stroke={C.skinDark} strokeWidth="2" fill="none" strokeLinecap="round" />
          </g>
        </svg>
      </div>
    )
  }

  const isVictory = stage === 'victory';

  return (
    <div className="md:w-80 md:h-80 relative anim-float md:mt-12 ">
      <svg viewBox="0 0 200 200" className="w-full h-full overflow-visible drop-shadow-2xl">
        <defs>
          <filter id="fireGlow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="2.5" result="coloredBlur" />
            <feMerge><feMergeNode in="coloredBlur" /><feMergeNode in="SourceGraphic" /></feMerge>
          </filter>
          <linearGradient id="fireGradient" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#ffffff" stopOpacity="1" />
            <stop offset="30%" stopColor="#fcd34d" stopOpacity="1" />
            <stop offset="70%" stopColor="#ef4444" stopOpacity="0.8" />
            <stop offset="100%" stopColor="#ef4444" stopOpacity="0" />
          </linearGradient>
        </defs>

        {isVictory && (
          <g className="rays-spin" transform="translate(100, 100)" opacity="0.6">
            {[0, 45, 90, 135, 180, 225, 270, 315].map((deg, i) => (
              <path key={i} d="M-10 -120 L 10 -120 L 0 0 Z" fill={C.rays} transform={`rotate(${deg})`} />
            ))}
          </g>
        )}

        {isVictory && (
          <g>
            <circle cx="50" cy="0" r="3" fill="#60a5fa" className="confetti-p" style={{ animationDelay: '0s' }} />
            <rect x="150" y="-20" width="6" height="6" fill="#f472b6" className="confetti-p" style={{ animationDelay: '0.5s' }} />
            <path d="M100 -10 L 105 0 L 95 0 Z" fill="#facc15" className="confetti-p" style={{ animationDelay: '1s' }} />
            <circle cx="20" cy="-30" r="4" fill="#a78bfa" className="confetti-p" style={{ animationDelay: '1.5s' }} />
            <rect x="180" y="-40" width="5" height="8" fill="#34d399" className="confetti-p" style={{ animationDelay: '0.2s' }} />
          </g>
        )}

        <path d="M100 170 Q 140 210 170 140" fill="none" stroke={C.skin} strokeWidth="16" strokeLinecap="round" />

        <g className="wing-l">
          <path d="M65 115 Q 0 40 0 90 Q 20 100 35 125 Q 55 115 65 115 Z" fill={C.wing} stroke={C.skinDark} strokeWidth="2" />
          <path d="M65 115 Q 35 80 35 125" fill="none" stroke={C.skinDark} strokeWidth="1" opacity="0.4" />
        </g>
        <g className="wing-r">
          <path d="M135 115 Q 200 40 200 90 Q 180 100 165 125 Q 145 115 135 115 Z" fill={C.wing} stroke={C.skinDark} strokeWidth="2" />
          <path d="M135 115 Q 165 80 165 125" fill="none" stroke={C.skinDark} strokeWidth="1" opacity="0.4" />
        </g>

        <path d="M80 175 Q 70 200 90 200 Q 100 195 95 175" fill={C.skin} stroke={C.skinDark} strokeWidth="2" />
        <path d="M120 175 Q 130 200 110 200 Q 100 195 105 175" fill={C.skin} stroke={C.skinDark} strokeWidth="2" />
        <ellipse cx="100" cy="135" rx="45" ry="50" fill={C.skin} stroke={C.skinDark} strokeWidth="3" />
        <path d="M82 115 Q 100 185 118 115" fill={C.belly} />

        <circle cx="100" cy="85" r="45" fill={C.skin} stroke={C.skinDark} strokeWidth="3" />
        <path d="M70 55 L 55 30 L 80 45 Z" fill={C.horn} stroke={C.skinDark} strokeWidth="2" />
        <path d="M130 55 L 145 30 L 120 45 Z" fill={C.horn} stroke={C.skinDark} strokeWidth="2" />

        {isVictory && (
          <g transform="translate(101, 36)">
            <g className="crown-anim">
              <path d="M-15 0 L -15 -15 L -5 -5 L 0 -20 L 5 -5 L 15 -15 L 15 0 Z" fill="#fbbf24" stroke="#b45309" strokeWidth="2" />
            </g>
          </g>
        )}

        <g transform="translate(100, 85)">
          <path d="M-22 -8 L -5 -2" stroke={C.skinDark} strokeWidth="3" strokeLinecap="round" />
          <path d="M22 -8 L 5 -2" stroke={C.skinDark} strokeWidth="3" strokeLinecap="round" />
          <circle cx="-14" cy="2" r="6" fill="#1e293b" /> <circle cx="-16" cy="0" r="2" fill="white" />
          <circle cx="14" cy="2" r="6" fill="#1e293b" /> <circle cx="12" cy="0" r="2" fill="white" />
          <g transform="translate(-65, -45)" filter="url(#fireGlow)">
            <circle r="10" fill="url(#fireGradient)" className="fire-particle" />
            <circle r="8" fill="url(#fireGradient)" className="fire-particle" style={{ animationDelay: '0.2s', animationDuration: '0.9s' }} />
            <circle r="6" fill="url(#fireGradient)" className="fire-particle" style={{ animationDelay: '0.4s', animationDuration: '1.1s' }} />
          </g>
        </g>
      </svg>
    </div>
  )
}

// 4. MAIN PAGE
export default function DiaryPage() {
  const [activeTab, setActiveTab] = useState<'today' | 'weekly' | 'monthly'>('monthly');
  const [testDays, setTestDays] = useState(17);
  const [showCalendarSelect, setShowCalendarSelect] = useState(false);
  const [selectedWeekIndex, setSelectedWeekIndex] = useState(0);
  const [currentMonth, setCurrentMonth] = useState(new Date().getMonth() + 1);
  const [currentYear, setCurrentYear] = useState(new Date().getFullYear());

  // Fetch monthly data from API
  const { data: monthlyData, isLoading: monthlyLoading } = useMonthlyTracking(currentMonth, currentYear);
  const { data: streakData } = useMonthlyStreak(currentMonth, currentYear);

  const { chartData, scoresData } = useMemo(() => getWeeklyData(selectedWeekIndex), [selectedWeekIndex]);

  // Generate calendar for current month
  const monthlyCalendar = useMemo(() => {
    const daysInMonth = new Date(currentYear, currentMonth, 0).getDate();
    return Array.from({ length: daysInMonth }, (_, i) => ({
      day: i + 1,
      status: 'default'
    }));
  }, [currentMonth, currentYear]);

  let stage = 'egg';
  let message = "Start Journey";
  const percent = (testDays / GOAL_DAYS) * 100;
  if (testDays <= 4) { stage = 'egg'; message = "Found a Dragon Egg!"; }
  else if (testDays <= 7) { stage = 'cracking'; message = "It's about to hatch!"; }
  else if (testDays <= 12) { stage = 'baby'; message = "A Baby Dragon!"; }
  else if (testDays <= 16) { stage = 'teen'; message = "Growing Strong!"; }
  else if (testDays < 20) { stage = 'adult'; message = "Dragon Evolved!"; }
  else { stage = 'victory'; message = "MASTER OF DRAGONS!"; }

  const isVictory = stage === 'victory';
  const todayProgress = Math.min(100, (TODAY_COMPLETED_TASKS / DAILY_TARGET_TASKS) * 100);
  const circleOffset = 283 - (283 * todayProgress) / 100;

  const handlePrevWeek = () => { if (selectedWeekIndex < AVAILABLE_WEEKS.length - 1) setSelectedWeekIndex(prev => prev + 1); };
  const handleNextWeek = () => { if (selectedWeekIndex > 0) setSelectedWeekIndex(prev => prev - 1); };

  // Handle month navigation
  const handlePrevMonth = () => {
    if (currentMonth === 1) {
      setCurrentMonth(12);
      setCurrentYear(currentYear - 1);
    } else {
      setCurrentMonth(currentMonth - 1);
    }
  };

  const handleNextMonth = () => {
    if (currentMonth === 12) {
      setCurrentMonth(1);
      setCurrentYear(currentYear + 1);
    } else {
      setCurrentMonth(currentMonth + 1);
    }
  };

  // Calculate monthly stats from API data
  const monthlyStats = useMemo(() => {
    if (!monthlyData) return { averageScore: 0, totalHours: 0, activeDays: new Set() };

    const activeDays = new Set<number>();
    monthlyData.chart_data.forEach(point => {
      // Parse day from label format "DD/MM"
      const day = parseInt(point.label.split('/')[0]);
      // Only add days that have sessions
      if (point.count > 0) {
        activeDays.add(day);
      }
    });

    return {
      averageScore: 7.9, // Calculate from sessions when available
      totalHours: Math.round((monthlyData.total_duration / 60) * 10) / 10,
      activeDays
    };
  }, [monthlyData]);

  const monthNames = ['January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'];
  const currentMonthName = monthNames[currentMonth - 1];

  return (
    <>
      <style>{gameStyles}</style>

      {/* CONTAINER CHÍNH */}
      <div className="w-full h-full bg-transparent flex items-center justify-center p-0 md:p-6">

        {/* CARD DASHBOARD - POINT 1: SIDEBAR 400px (Rộng hơn) */}
        <div className="w-full max-w-md bg-white rounded-3xl border border-white/40 flex flex-col max-h-full overflow-hidden 
                      md:w-full md:max-w-none md:h-full md:grid md:grid-cols-[400px_1fr] md:gap-0 md:shadow-2xl md:bg-white md:border-none md:rounded-2xl">

          {/* SIDEBAR (Web) - Cố định layout */}
          <div className="hidden md:flex flex-col bg-gray-50/50 border-r border-gray-100 h-full overflow-hidden relative">

            {/* Phần nội dung chính: Căn giữa theo chiều dọc */}
            <div className={`flex-1 flex flex-col items-center p-8 relative ${isVictory ? 'bg-gradient-to-b from-yellow-50/50 to-orange-50/50' : ''}`}>

              {/* 1. Tiêu đề - Vị trí tuyệt đối hoặc cố định ở trên cùng */}
              <h2 className="text-xs font-bold text-gray-400 tracking-widest uppercase mt-4 mb-2">Your Companion</h2>

              {/* 2. KHUNG CHỨA RỒNG CỐ ĐỊNH (Quan trọng) 
                     - h-[340px]: Chiều cao cố định (đủ chứa con rồng lớn nhất w-80 h-80 ~ 320px)
                     - flex items-center justify-center: Để con rồng luôn nằm giữa khung này
                 */}
              <div className="h-[340px] w-full flex items-center justify-center">
                <div className="scale-100 transition-transform duration-500">
                  <MascotDragon stage={stage} />
                </div>
              </div>

              {/* 3. Phần thông tin Text & Progress - Nằm cố định bên dưới */}
              <div className="w-full flex flex-col items-center mt-20">
                <h3 className={`text-2xl font-black uppercase tracking-wide text-center h-8 ${isVictory ? 'text-yellow-600' : 'text-gray-800'}`}>
                  {message}
                </h3>
                <p className="text-sm text-gray-400 mt-2 font-bold">{testDays}/{GOAL_DAYS} Days</p>

                <div className="w-3/4 h-3 bg-gray-200 rounded-full overflow-hidden mt-4">
                  <div className={`h-full transition-all duration-700 ${isVictory ? 'bg-yellow-500' : 'bg-green-500'}`} style={{ width: `${percent}%` }}></div>
                </div>
              </div>
            </div>

            {/* Slider Test - Giữ nguyên ở đáy */}
            <div className="p-6 border-t border-gray-100 bg-white mt-auto">
              <input type="range" min="1" max="20" value={testDays} onChange={(e) => setTestDays(Number(e.target.value))} className="w-full h-1 bg-gray-200 rounded-lg accent-gray-400 cursor-pointer" />
              <p className="text-[10px] text-center text-gray-400 mt-2">Adjust Progress (Demo)</p>
            </div>
          </div>

          {/* MAIN CONTENT */}
          <div className="flex flex-col h-full overflow-hidden relative">

            {/* HEADER COMPONENT */}
            <header className="px-5 py-5 bg-white md:bg-white md:border-b md:border-gray-50 rounded-t-3xl md:rounded-none text-center md:text-left flex-shrink-0 flex items-center justify-between">
              <div>
                <h1 className="text-xl font-bold text-gray-900">Diary Insights</h1>
                <p className="hidden md:block text-xs text-gray-400 font-medium">Tracking your daily progress</p>
              </div>
              <div className="hidden md:flex bg-gray-100 p-1 rounded-lg">
                {(['today', 'weekly', 'monthly'] as const).map((tab) => (
                  <button key={tab} onClick={() => setActiveTab(tab)}
                    className={`px-6 py-2 text-xs font-bold rounded-md capitalize transition-all ${activeTab === tab ? 'bg-orange-500 text-white shadow-md' : 'text-gray-500 hover:text-orange-600 hover:bg-white'}`}>
                    {tab}
                  </button>
                ))}
              </div>
            </header>

            {/* BODY CONTENT - POINT 2: CONSISTENT SIZE */}
            <div className="px-5 pb-5 md:p-8 md:bg-[#FAFAFA] flex-1 overflow-hidden flex flex-col h-full">

              {/* MOBILE TABS */}
              <div className="md:hidden bg-gray-100 p-1 rounded-full flex flex-shrink-0 mb-4">
                {(['today', 'weekly', 'monthly'] as const).map((tab) => (
                  <button key={tab} onClick={() => setActiveTab(tab)}
                    className={`flex-1 py-2 text-sm font-bold rounded-full capitalize transition-all duration-200 ${activeTab === tab ? 'bg-gradient-to-r from-orange-500 to-pink-500 text-white shadow-md' : 'text-gray-500 hover:text-gray-700'}`}>
                    {tab}
                  </button>
                ))}
              </div>

              {/* === TAB 1: TODAY === */}
              {activeTab === 'today' && (
                <div className="flex flex-col md:grid md:grid-cols-[400px_1fr] md:gap-8 overflow-hidden animate-fadeIn h-full">

                  {/* LEFT COLUMN: STATIC */}
                  <div className="flex flex-col gap-4 flex-shrink-0 md:h-full md:overflow-hidden">
                    <div className="bg-white rounded-2xl p-6 border border-gray-100 shadow-sm flex flex-col h-full">

                      {/* LAYOUT MỚI: Flex Column (Trên: Vòng tròn, Dưới: 2 thẻ ngang) */}
                      <div className="flex flex-col h-full justify-between">

                        {/* 1. Circle Chart (Lên trên, căn giữa, chiếm phần lớn không gian) */}
                        <div className="flex flex-col items-center justify-center relative flex-1">
                          <h2 className="absolute top-0 w-full text-center text-xs font-bold text-gray-400 uppercase tracking-widest">Daily Goal</h2>
                          <div className="relative w-40 h-40 md:w-48 md:h-48 mt-6 md:mt-0">
                            <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
                              <circle cx="50" cy="50" r="45" stroke="#f3f4f6" strokeWidth="8" fill="transparent" />
                              <circle cx="50" cy="50" r="45" stroke="url(#gradient)" strokeWidth="8" fill="transparent" strokeDasharray="283" strokeDashoffset={circleOffset} strokeLinecap="round" />
                              <defs><linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stopColor="#f97316" /><stop offset="100%" stopColor="#ec4899" /></linearGradient></defs>
                            </svg>
                            <div className="absolute top-0 left-0 w-full h-full flex flex-col items-center justify-center">
                              <span className="text-5xl font-extrabold text-gray-900">{TODAY_COMPLETED_TASKS}</span>
                            </div>
                          </div>
                          {/* Chữ to hơn một chút (text-xs hoặc text-sm) */}
                          <p className="mt-4 text-center text-sm font-bold text-gray-500">Mission: Complete 5 tasks!</p>
                        </div>

                        {/* 2. Stats (Xuống dưới, nằm ngang cạnh nhau) */}
                        <div className="grid grid-cols-2 gap-4 w-full mt-4 flex-shrink-0">
                          <div className="bg-purple-50 p-4 rounded-2xl flex flex-col justify-center items-center gap-1 border border-purple-100 w-full">
                            <div className="p-2 bg-purple-100 rounded-full mb-1"><ClockIcon className="w-5 h-5 text-purple-600" /></div>
                            <span className="text-[10px] text-gray-500 uppercase font-bold">Time</span>
                            <span className="text-2xl font-bold text-gray-800">35m</span>
                          </div>

                          <div className="bg-orange-50 p-4 rounded-2xl flex flex-col justify-center items-center gap-1 border border-orange-100 w-full">
                            <div className="p-2 bg-orange-100 rounded-full mb-1"><FireIcon className="w-5 h-5 text-orange-600" /></div>
                            <span className="text-[10px] text-gray-500 uppercase font-bold">Streak</span>
                            <span className="text-2xl font-bold text-gray-800">12</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* RIGHT COLUMN */}
                  <div className="bg-white rounded-2xl p-4 border border-gray-100 shadow-sm flex flex-col h-full overflow-hidden mt-4 md:mt-0">
                    <h2 className="text-sm font-bold text-gray-900 mb-3 flex items-center gap-2 flex-shrink-0">
                      <TrophyIcon className="hidden md:block w-4 h-4 text-yellow-500" />
                      Today's Sessions
                    </h2>
                    <div className="space-y-3 overflow-y-auto custom-scroll flex-1 pr-1 overscroll-none">
                      {TODAY_ACTIVITIES.map((item) => (
                        <div key={item.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-xl md:border md:border-transparent md:hover:border-gray-200 md:hover:bg-white md:transition-all">
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-full bg-white flex items-center justify-center shadow-sm text-lg border border-gray-100">🎓</div>
                            <div>
                              <h3 className="text-sm font-bold text-gray-900">{item.title}</h3>
                              <p className="text-xs text-gray-500 flex items-center gap-1"><ClockIcon className="w-3 h-3" /> {item.duration}</p>
                            </div>
                          </div>
                          <div className="flex flex-col items-end gap-1">
                            <span className="text-xs font-bold text-gray-700">{item.completedTasks}/{item.totalTasks} tasks</span>
                            <div className="w-10 h-1 bg-gray-200 rounded-full overflow-hidden">
                              <div className="h-full bg-green-500" style={{ width: `${(item.completedTasks / item.totalTasks) * 100}%` }}></div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* === TAB 2: WEEKLY === */}
              {activeTab === 'weekly' && (
                <div className="flex flex-col gap-4 overflow-hidden animate-fadeIn md:grid md:grid-cols-[1fr_380px] md:gap-6 h-full">

                  {/* LEFT: CHART SECTION */}
                  <section className="bg-white rounded-2xl p-4 border border-gray-100 shadow-sm flex flex-col h-full">
                    <div className="flex items-center justify-between mb-4 flex-shrink-0">
                      <h2 className="text-sm font-bold text-gray-900">Daily tasks</h2>
                      <div className="flex items-center bg-gray-50 rounded-lg p-0.5 border border-gray-100">
                        <button onClick={handleNextWeek} disabled={selectedWeekIndex === 0} className="p-1.5 hover:bg-white hover:shadow-sm rounded-md text-gray-400 hover:text-indigo-600 disabled:opacity-30 transition-all"><ChevronLeftIcon className="w-4 h-4" /></button>
                        <div className="relative">
                          <button onClick={() => setShowCalendarSelect(!showCalendarSelect)} className="flex items-center gap-1 px-3 py-1 text-xs font-bold text-gray-700 min-w-[120px] justify-center hover:text-indigo-600 transition-colors">
                            <CalendarDaysIcon className="w-3.5 h-3.5 text-indigo-500" />
                            {AVAILABLE_WEEKS.find(w => w.id === selectedWeekIndex)?.label}
                          </button>
                          {showCalendarSelect && (
                            <div className="absolute right-0 top-full mt-2 w-48 bg-white shadow-xl rounded-xl z-20 border border-gray-100 p-1 overflow-hidden animate-fadeIn">
                              {AVAILABLE_WEEKS.map((w) => (
                                <div key={w.id} onClick={() => { setSelectedWeekIndex(w.id); setShowCalendarSelect(false) }} className={`p-2 text-[10px] rounded-lg cursor-pointer flex justify-between items-center ${selectedWeekIndex === w.id ? 'bg-indigo-50 text-indigo-600 font-bold' : 'text-gray-600 hover:bg-gray-50'}`}>
                                  {w.label} {selectedWeekIndex === w.id && <CheckCircleIcon className="w-3 h-3" />}
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                        <button onClick={handlePrevWeek} disabled={selectedWeekIndex === AVAILABLE_WEEKS.length - 1} className="p-1.5 hover:bg-white hover:shadow-sm rounded-md text-gray-400 hover:text-indigo-600 disabled:opacity-30 transition-all"><ChevronRightIcon className="w-4 h-4" /></button>
                      </div>
                    </div>

                    {/* === UPDATE: SPREAD OUT EVENLY ON DESKTOP, KEEP CENTERED ON MOBILE === */}
                    <div className="flex-1 flex flex-col justify-center gap-4 md:justify-between md:gap-0 md:py-4 px-2 overflow-y-auto custom-scroll">
                      {chartData.map((item, index) => {
                        const percent = Math.min(100, (item.value / DAILY_TARGET_TASKS) * 100);
                        return (
                          <div key={index} className="flex items-center gap-3 w-full">
                            <span className="w-8 text-[10px] font-bold text-gray-400 uppercase text-right">{item.day}</span>

                            {/* Thanh bar: Mobile h-3, Desktop tăng lên h-4 hoặc h-5 cho dày dặn */}
                            <div className="flex-1 h-3 md:h-5 bg-gray-100 rounded-full overflow-hidden relative group">
                              <div
                                className="h-full bg-gradient-to-r from-purple-400 to-indigo-500 rounded-full transition-all duration-1000 ease-out relative"
                                style={{ width: `${percent}%` }}
                              >
                                {/* Hiệu ứng bóng lóa nhẹ */}
                                <div className="absolute top-0 right-0 h-full w-full bg-gradient-to-b from-white/20 to-transparent" />
                              </div>
                            </div>

                            <span className="w-8 text-xs font-bold text-indigo-600 text-left">{item.value}/5</span>
                          </div>
                        )
                      })}
                    </div>
                  </section>

                  {/* RIGHT: SCORES LIST */}
                  <section className="bg-white rounded-2xl border border-gray-100 shadow-sm flex-1 flex flex-col overflow-hidden h-full">
                    <div className="p-4 md:p-3 md:border-b md:border-gray-50 flex-shrink-0">
                      <h2 className="text-sm font-bold text-gray-900">Average scores</h2>
                    </div>
                    <div className="overflow-y-auto custom-scroll flex-1 relative overscroll-none">
                      <div className="md:hidden space-y-2 px-4 pb-4">
                        {scoresData.map((item) => (
                          <div key={item.id} className="bg-white border border-gray-100 rounded-xl p-2.5 flex items-center shadow-sm">
                            <div className="grid grid-cols-[1fr,1fr,1fr,1.2fr,1fr] gap-1 w-full items-center">
                              <div className="flex flex-col text-left pl-1">
                                <span className="text-[9px] text-gray-400 uppercase font-bold leading-tight">{item.month}</span>
                                <span className="text-sm font-bold text-gray-900 leading-tight">{item.day}</span>
                              </div>
                              <div className="flex justify-center"><div className="w-8 h-8 rounded-full bg-orange-500 text-white flex items-center justify-center font-bold text-[10px] shadow-sm">{item.score}</div></div>
                              <div className="flex justify-center"><div className="w-8 h-8 rounded-full bg-red-500 text-white flex items-center justify-center font-bold text-[10px] shadow-sm">{item.fluency}</div></div>
                              <div className="flex justify-center"><div className="w-8 h-8 rounded-full bg-yellow-500 text-white flex items-center justify-center font-bold text-[10px] shadow-sm">{item.pronunciation}</div></div>
                              <div className="flex justify-center relative"><div className="w-8 h-8 rounded-full bg-green-500 text-white flex items-center justify-center font-bold text-[10px] shadow-sm">{item.accuracy}</div></div>
                            </div>
                          </div>
                        ))}
                      </div>
                      <table className="hidden md:table w-full text-left border-collapse">
                        <thead className="text-[9px] text-gray-400 font-bold uppercase tracking-wider sticky top-0 bg-white z-10 shadow-sm">
                          <tr>
                            <th className="p-3">Date</th>
                            <th className="p-3 text-center">Score</th>
                            <th className="p-3 text-center">Fluency</th>
                            <th className="p-3 text-center">Pronunce</th>
                            <th className="p-3 text-center">Accuracy</th>
                          </tr>
                        </thead>
                        <tbody className="text-xs">
                          {scoresData.map((item) => (
                            <tr key={item.id} className="hover:bg-gray-50 border-b border-gray-50 last:border-0 cursor-pointer transition-colors">
                              <td className="p-3">
                                <div className="flex flex-col">
                                  <span className="text-[9px] text-gray-400 font-bold uppercase">{item.month}</span>
                                  <span className="text-sm font-bold text-gray-900">{item.day}</span>
                                </div>
                              </td>
                              <td className="p-3 text-center"><div className="inline-flex w-8 h-8 rounded-full bg-orange-500 text-white items-center justify-center font-bold text-[10px] shadow-sm">{item.score}</div></td>
                              <td className="p-3 text-center font-bold text-gray-600">{item.fluency}</td>
                              <td className="p-3 text-center font-bold text-gray-600">{item.pronunciation}</td>
                              <td className="p-3 text-center"><span className="font-bold text-green-600 bg-green-50 px-2 py-0.5 rounded-md text-[10px]">{item.accuracy}</span></td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </section>
                </div>
              )}

              {/* === TAB 3: MONTHLY === */}
              {activeTab === 'monthly' && (
                <div className="flex flex-col gap-6 overflow-hidden animate-fadeIn md:grid md:grid-cols-[2fr_1fr] md:gap-8 md:items-start h-full">

                  {/* Calendar Section */}
                  <div className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm flex-1 flex flex-col h-full">
                    <div className="flex items-center justify-between mb-6 flex-shrink-0">
                      <button onClick={handlePrevMonth} className="p-1 hover:bg-gray-100 rounded-full text-gray-400">
                        <ChevronLeftIcon className="w-5 h-5" />
                      </button>
                      <h2 className="text-lg font-bold text-gray-900">{currentMonthName} {currentYear}</h2>
                      <button onClick={handleNextMonth} className="p-1 hover:bg-gray-100 rounded-full text-gray-400">
                        <ChevronRightIcon className="w-5 h-5" />
                      </button>
                    </div>
                    <div className="flex-1 flex flex-col justify-center">
                      <div className="grid grid-cols-7 mb-4 text-center">
                        {['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((d, i) => <span key={i} className="text-xs font-bold text-gray-400 uppercase">{d}</span>)}
                      </div>
                      <div className="grid grid-cols-7 gap-y-3 gap-x-1 justify-items-center md:gap-y-6 md:gap-x-4">
                        {monthlyCalendar.map((item, index) => {
                          const isActive = monthlyStats.activeDays.has(item.day);
                          const today = new Date();
                          const isToday = item.day === today.getDate() &&
                            currentMonth === (today.getMonth() + 1) &&
                            currentYear === today.getFullYear();

                          return (
                            <div key={index} className={`w-7 h-7 md:w-12 md:h-12 rounded-full flex items-center justify-center text-xs font-semibold shadow-sm transition-all
                                  ${isActive ? 'bg-orange-500 text-white shadow-orange-200' : ''}
                                  ${!isActive && item.day <= today.getDate() ? 'bg-gray-50 text-gray-300' : ''}
                                  ${isToday ? 'bg-gradient-to-r from-blue-500 to-purple-500 text-white ring-4 ring-blue-100' : ''}
                                  ${!isActive && !isToday && item.day > today.getDate() ? 'bg-transparent text-gray-200' : ''}
                                `}>
                              {item.day}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  </div>

                  {/* STATS SECTION */}
                  <div className="grid grid-cols-2 gap-3 flex-shrink-0 md:grid-cols-1 md:gap-6 md:h-full md:grid-rows-2">
                    <div className="bg-green-50 p-4 rounded-2xl border border-green-100 flex flex-col items-center justify-center md:p-8 md:shadow-sm h-full">
                      <span className="text-xs font-bold text-green-600 uppercase md:text-sm md:tracking-wider">Average Score</span>
                      <p className="text-2xl font-extrabold text-gray-900 mt-1 md:text-5xl md:mt-3">
                        {monthlyLoading ? '...' : monthlyStats.averageScore.toFixed(1)}
                      </p>
                    </div>
                    <div className="bg-blue-50 p-4 rounded-2xl border border-blue-100 flex flex-col items-center justify-center md:p-8 md:shadow-sm h-full">
                      <span className="text-xs font-bold text-blue-600 uppercase md:text-sm md:tracking-wider">Total Hours</span>
                      <p className="text-2xl font-extrabold text-gray-900 mt-1 md:text-5xl md:mt-3">
                        {monthlyLoading ? '...' : `${monthlyStats.totalHours}h`}
                      </p>
                    </div>
                  </div>

                  {/* MASCOT CARD MOBILE */}
                  <div className="md:hidden rounded-3xl p-6 border shadow-lg relative overflow-hidden flex flex-col items-center text-center transition-colors duration-500 
                      ${isVictory ? 'bg-gradient-to-b from-yellow-50 to-orange-100 border-yellow-200' : 'bg-gradient-to-b from-green-50 to-white border-green-100'}
                  ">
                    {/* 1. TẠO KHUNG CỐ ĐỊNH (FIXED HEIGHT) CHO RỒNG
                         - h-[280px]: Chiều cao cố định, đủ chứa con rồng lớn nhất (w-60 ~ 240px) + khoảng cách nhảy
                         - flex items-center justify-center: Căn giữa rồng trong khung này
                     */}
                    <div className="h-[280px] w-full flex items-center justify-center">
                      <MascotDragon stage={stage} />
                    </div>

                    {/* 2. CÁC PHẦN TEXT & SLIDER (Sẽ nằm ổn định bên dưới khung rồng) */}
                    <h3 className={`text-lg font-black mt-2 uppercase tracking-wide ${isVictory ? 'text-yellow-600' : 'text-gray-800'}`}>{message}</h3>
                    <p className="text-xs text-gray-500 mb-4 font-medium">{testDays}/{GOAL_DAYS} Days Completed</p>

                    <div className="w-full h-4 bg-gray-200 rounded-full overflow-hidden shadow-inner">
                      <div className={`h-full transition-all duration-700 ${isVictory ? 'bg-gradient-to-r from-yellow-400 to-orange-500' : 'bg-gradient-to-r from-green-400 to-green-600'}`} style={{ width: `${percent}%` }}></div>
                    </div>

                    <div className="w-full mt-6 pt-4 border-t border-dashed border-gray-200">
                      <input type="range" min="1" max="20" value={testDays} onChange={(e) => setTestDays(Number(e.target.value))} className="w-full h-1 bg-gray-300 rounded-lg appearance-none accent-green-600 cursor-pointer" />
                    </div>
                  </div>
                </div>
              )}

            </div>
          </div>
        </div>
      </div>
    </>
  );
}