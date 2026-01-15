import { NavLink } from 'react-router-dom';
import { HomeIcon, SparklesIcon, ChartBarIcon, HeartIcon, Cog6ToothIcon, ClockIcon, PencilSquareIcon, CalendarDaysIcon } from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';

const navigation = [
  { name: 'Trang chủ', href: '/', icon: HomeIcon, inDevelopment: false },
  { name: 'Lộ trình học tập', href: '/learning-path', icon: SparklesIcon, inDevelopment: true },
  { 
    name: 'Kịch bản của tôi', // Tên mới
    href: '/my-scenarios', // Route mới
    icon: PencilSquareIcon, // Icon mới
    inDevelopment: false // Kích hoạt
  },
  { name: 'Hiệu suất học tập', href: '/diary',       
    icon: ChartBarIcon,   
    inDevelopment: false },
  { name: 'Lịch sử luyện tập', href: '/history', icon: CalendarDaysIcon, inDevelopment: false },
  { name: 'Tình huống yêu thích', href: '/favorites', icon: HeartIcon, inDevelopment: true },
  { name: 'Cài đặt tài khoản', href: '/settings', icon: Cog6ToothIcon, inDevelopment: true },
];

const recentItems = [
  { name: 'Phỏng vấn thực tập sinh', href: '#' },
  { name: 'Báo cáo trễ deadline', href: '#' },
];

const handleMouseMove = (e: any) => {
  const el = e.currentTarget;
  const rect = el.getBoundingClientRect();
  const x = e.clientX - rect.left;
  const y = e.clientY - rect.top;
  const xPercent = Math.round((x / rect.width) * 100);
  const yPercent = Math.round((y / rect.height) * 100);
  el.style.setProperty('--mouse-x-percent', `${xPercent}%`);
  el.style.setProperty('--mouse-y-percent', `${yPercent}%`);
};

const handleMouseLeave = (e: any) => {
  e.currentTarget.style.setProperty('--mouse-x-percent', `50%`);
  e.currentTarget.style.setProperty('--mouse-y-percent', `50%`);
};

interface SidebarProps {
  isExpanded: boolean;
}

export default function Sidebar({ isExpanded }: SidebarProps) {
  const handleNavigationClick = (item: typeof navigation[0]) => {
    if (item.inDevelopment) {
      toast('Tính năng đang phát triển!', {
        icon: 'ℹ️',
        duration: 2000,
        style: {
          background: '#FFEDD5', // primary-100 (cam)
          color: '#9A3412',      // primary-800 (cam)
          borderRadius: '8px',
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
          padding: '8px 16px',
          fontSize: '14px',
        },
      });
      return false;
    }
    return true;
  };

  return (
    <aside className={`hidden md:flex flex-shrink-0 flex-col bg-transparent 
                       transition-all duration-300 ease-in-out ${isExpanded ? 'w-64' : 'w-20'}`}>
      
      <nav 
        className={`h-full flex flex-col overflow-y-auto ${isExpanded ? 'p-4' : 'p-2'}`}
      >
        
        <ul className="space-y-2">
          {navigation.map((item) => (
            <li key={item.name}>
              <NavLink
                key={item.name}
                to={item.href}
                end={item.href === '/'}
                onClick={(e) => {
                    if (item.inDevelopment) {
                        e.preventDefault();
                        handleNavigationClick(item);
                    }
                }}
                
                onMouseMove={handleMouseMove}
                onMouseLeave={handleMouseLeave}
                
                className={({ isActive }) =>
                  `group flex transform transition-all duration-200 rounded-lg shadow-sm
                   ${
                     isExpanded 
                       ? 'flex-row items-center px-3 py-3' 
                       : 'flex-col items-center justify-center px-1 py-3 text-center' 
                   }
                   ${
                     isActive
                       ? 'bg-hologram-static shadow-lg' // Nút active: hologram TĨNH
                       : 'bg-white text-primary-700 ' + // Nút inactive:
                         'hover:btn-hologram-mouse hover:shadow-md hover:-translate-y-0.5 ' + // hover -> hologram DI CHUYỂN
                         'active:btn-hologram-mouse active:scale-97'
                   }`
                }
              >
                <item.icon className={`h-6 w-6 ${isExpanded ? 'mr-3' : ''}`} />
                
                <span className={`font-medium 
                                  ${
                                    isExpanded 
                                      ? 'text-sm whitespace-nowrap overflow-hidden' 
                                      : 'text-xs mt-1'
                                  }`}>
                  {item.name}
                </span>
              </NavLink>
            </li>
          ))}
        </ul>

        {/* Mục "Gần đây" (chỉ hiển thị khi mở rộng) */}
        {isExpanded && (
          <div className="mt-8">
            <h3 className="px-3 text-xs font-semibold uppercase text-gray-500 tracking-wider">
              Gần đây
            </h3>
            <ul className="mt-2 space-y-1">
              {recentItems.map((item) => (
                <li key={item.name}>
                  <NavLink
                    to={item.href}
                    className="group flex items-center px-3 py-2 text-sm font-medium rounded-md
                               text-gray-600 hover:bg-gray-100 hover:text-gray-900"
                  >
                    <ClockIcon className="mr-3 h-5 w-5 text-gray-400" />
                    <span className="truncate">{item.name}</span>
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        )}
      </nav>
      
    </aside>
  );
}