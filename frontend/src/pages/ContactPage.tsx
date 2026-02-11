import { Link } from "react-router-dom";
import { useEffect } from 'react';
import grabImg from '@/assets/grab.jpg';
type ActivityItem = {
  id: string;
  title: string;
  subtitle: string;
  score?: number;
  scoreColor?: string;
  image?: string;
  date?: string;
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
          </div>

          <div className="text-right flex-shrink-0 mt-3 sm:mt-0 sm:ml-4">
            {item.score !== undefined && (
              <div className={`font-bold ${item.scoreColor} flex items-center gap-2 justify-end`}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
                  <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="1.5" opacity="0.15" />
                  <circle cx="12" cy="12" r="6" stroke="currentColor" strokeWidth="1.5" fill="none" />
                  <circle cx="12" cy="12" r="2" fill="currentColor" />
                </svg>
                <span>{item.score} / 10</span>
              </div>
            )}
            <div className="mt-2">
              <Link
                to={`/feedback?sessionId=${item.sessionId}`}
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
const mockActivities: ActivityItem[] = [
  {
    id: '1',
    title: 'Phỏng vấn trực tuyến',
    subtitle: 'Junior software developer - Paradox',
    score: 8.6,
    scoreColor: 'text-green-600',
    image: '/images/hotrodongnghiep.jpg',
    date: '2025-11-26',
    category: 'Interview',
    tags: ['Tình huống A'],
    sessionId: 1,
    scenarioId: 1,
  },
  {
    id: '2',
    title: 'Luyện giao tiếp cùng khách hàng - Grab',
    subtitle: 'Nhân viên Grab',
    score: 8.1,
    scoreColor: 'text-green-600',
    image: grabImg,
    date: '2025-11-26',
    category: 'Grab Support',
    tags: ['Tình huống B', 'Customer'],
    sessionId: 2,
    scenarioId: 2,
  },
  {
    id: '3',
    title: 'Đề xuất tăng lương',
    subtitle: 'Staff',
    score: 6.8,
    scoreColor: 'text-orange-500',
    image: '/images/dexuattangluong.jpg',
    date: '2025-09-03',
    category: 'Staff - Boss',
    tags: ['Tình huống C'],
    sessionId: 3,
    scenarioId: 3,
  },
  {
    id: '4',
    title: 'Phỏng vấn thực tập sinh AI',
    subtitle: 'Interviewee',
    score: 4.9,
    scoreColor: 'text-red-600',
    image: '/images/thuctapsinh.jpg',
    date: '2025-09-03',
    category: 'Interview',
    tags: ['Tình huống A'],
    sessionId: 4,
    scenarioId: 4,
  },
];
export default function UserSessionHistory() {
  useEffect(() => {
    document.title = 'Lịch sử hoạt động - Speakee';
    return () => { document.title = 'Speakee'; };
  }, []);

  return (
    <div className="mt-12 mb-8">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-900">History</h2>
        <Link
          to="/history"
          className="text-primary-600 hover:text-primary-700 font-medium text-sm flex items-center gap-1 transition-colors"
        >
          View all
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
          </svg>
        </Link>
      </div>

      {mockActivities.length > 0 ? (
        <div className="space-y-4">
          {mockActivities.slice(0, 3).map((activity) => (
            <ActivityCard key={activity.id} item={activity} />
          ))}
        </div>
      ) : (
        <div className="text-center py-8 text-gray-500">
          Chưa có lịch sử hoạt động
        </div>
      )}
    </div>)

}
