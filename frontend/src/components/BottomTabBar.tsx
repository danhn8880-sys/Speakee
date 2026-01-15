import { NavLink } from 'react-router-dom';
import toast from 'react-hot-toast';

import { 
  HomeIcon as HomeOutline, 
  SparklesIcon as SparklesOutline, 
  GlobeAltIcon as GlobeOutline, 
  HeartIcon as HeartOutline, 
  PencilSquareIcon as MyScenariosOutline 
} from '@heroicons/react/24/outline';
import { 
  HomeIcon as HomeSolid, 
  SparklesIcon as SparklesSolid, 
  GlobeAltIcon as GlobeSolid, 
  HeartIcon as HeartSolid, 
  PencilSquareIcon as MyScenariosSolid
} from '@heroicons/react/24/solid';

const navigation = [
  { name: 'Trang chủ', href: '/', iconOutline: HomeOutline, iconSolid: HomeSolid, inDevelopment: false },
  { name: 'Lộ trình', href: '/learning-path', iconOutline: SparklesOutline, iconSolid: SparklesSolid, inDevelopment: true },
  
  { 
    name: 'Kịch bản', 
    href: '/my-scenarios', 
    iconOutline: MyScenariosOutline, 
    iconSolid: MyScenariosSolid, 
    inDevelopment: false 
  },

  { 
    name: 'Hiệu suất', // Bạn có thể đổi tên 'Vai trò' thành 'Hiệu suất' cho giống Desktop
    href: '/diary', 
    iconOutline: GlobeOutline, 
    iconSolid: GlobeSolid, 
    inDevelopment: false // <--- QUAN TRỌNG: Sửa thành false để kích hoạt chuyển trang
  },
  { name: 'Yêu thích', href: '/favorites', iconOutline: HeartOutline, iconSolid: HeartSolid, inDevelopment: true },
];

interface BottomTabBarProps {
  isVisible: boolean;
}

export default function BottomTabBar({ isVisible }: BottomTabBarProps) {

  const handleToastClick = () => {
    toast('Tính năng đang phát triển!', {
      icon: 'ℹ️',
      duration: 2000,
      style: {
        background: '#FFEDD5', 
        color: '#9A3412',      
        borderRadius: '8px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
        padding: '8px 16px',
        fontSize: '14px',
      },
    });
  };

  const commonButtonClass = "flex items-center justify-center w-1/5 h-full"; 
  const activeIconClass = "h-6 w-6 text-gray-900";
  const inactiveIconClass = "h-6 w-6 text-gray-500 hover:text-gray-700";

  return (
    <nav className={`
        md:hidden fixed bottom-0 left-0 right-0 z-20 
        bg-white
        border-t border-gray-100
        shadow-[0_-2px_8px_rgba(0,0,0,0.05)]
        pb-[env(safe-area-inset-bottom)]
        
        transition-transform duration-300 ease-in-out
        ${isVisible ? 'translate-y-0' : 'translate-y-full'}
      `}
    >
      
      <div 
        className="flex justify-around items-center max-w-lg mx-auto h-12"
      >
        {navigation.map((item) => (
          
          item.inDevelopment ? (
            <button
              key={item.name}
              onClick={handleToastClick}
              className={`${commonButtonClass}`} 
              aria-label={item.name}
            >
              <item.iconOutline className={inactiveIconClass} />
            </button>
          ) : (
            <NavLink
              key={item.name}
              to={item.href}
              end={item.href === '/'}
              className={`${commonButtonClass}`} 
              aria-label={item.name}
            >
              {({ isActive }) => (
                isActive 
                  ? <item.iconSolid className={activeIconClass} /> 
                  : <item.iconOutline className={inactiveIconClass} />
              )}
            </NavLink>
          )

        ))}
      </div>
    </nav>
  );
}