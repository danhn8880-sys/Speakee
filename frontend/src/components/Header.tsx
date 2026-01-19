import { MagnifyingGlassIcon, BellIcon, UserCircleIcon, Bars3Icon, CalendarDaysIcon, ArrowRightOnRectangleIcon } from '@heroicons/react/24/outline';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { useState, useRef, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';

// Header nhận 2 hàm: 1 cho desktop, 1 cho mobile
interface HeaderProps {
  toggleSidebar: () => void;
  toggleMobileMenu: () => void;
}

export default function Header({ toggleSidebar, toggleMobileMenu }: HeaderProps) {
  const { logout, user } = useAuth();
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleLogout = () => {
    setIsDropdownOpen(false);
    logout();
    toast.success('Đã đăng xuất thành công!');
  };

  const showInProgressToast = () => {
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
  };

  return (
    <header className="flex justify-between md:grid md:grid-cols-3 h-16 flex-shrink-0 items-center
                     z-50 sticky top-0 overflow-visible
                     bg-white/30 backdrop-blur-md shadow-sm
                     border-b border-white/20 px-4 sm:px-6">

      {/* CỤM 1: BÊN TRÁI (Nút 3 gạch và Logo) - Giữ nguyên */}
      <div className="flex items-center space-x-2 flex-shrink-0">

        {/* Nút 3 gạch cho Desktop (ẩn trên mobile) */}
        <button
          onClick={toggleSidebar}
          className="hidden md:block p-2 rounded-full text-gray-700 hover:bg-gray-100"
        >
          <Bars3Icon className="h-6 w-6" />
        </button>
        {/* Nút 3 gạch cho Mobile (ẩn trên desktop) */}
        <button
          onClick={toggleMobileMenu}
          className="md:hidden p-2 rounded-full text-gray-700 hover:bg-gray-100"
        >
          <Bars3Icon className="h-6 w-6" />
        </button>

        <Link to="/" className="text-2xl font-bold text-gray-900 hover:text-primary-600 transition-colors">
          Speakee
        </Link>
      </div>

      {/* CỤM 2: THANH TÌM KIẾM (Desktop) */}
      <div className="hidden md:flex justify-self-center w-full max-w-2xl">
        <div className="relative w-full">
          <span className="absolute inset-y-0 left-0 flex items-center pl-3">
            <MagnifyingGlassIcon className="h-5 w-5 text-gray-400" />
          </span>
          <input
            type="search"
            placeholder="Tìm kiếm tình huống..."
            className="block w-full rounded-full py-2 pl-10 pr-4
                       border border-gray-300
                       bg-white/90
                       text-gray-900
                       placeholder-gray-500
                       focus:ring-2 focus:ring-primary-500 focus:outline-none"
          />
        </div>
      </div>

      {/* CỤM 3: ICONS (Desktop) */}
      <div className="hidden md:flex items-center space-x-4 flex-shrink-0 justify-self-end">
        <Link to="/history" className="rounded-full p-2 text-gray-700 hover:bg-gray-100" aria-label="History">
          <CalendarDaysIcon className="h-6 w-6" />
        </Link>
        <Link
          to="/settings/notifications"
          className="rounded-full p-1 text-gray-700 hover:bg-gray-100"
          aria-label="Notifications"
        >
          <BellIcon className="h-6 w-6" />
        </Link>
        <div className="relative" ref={dropdownRef}>
          <button
            onClick={() => setIsDropdownOpen(!isDropdownOpen)}
            className="rounded-full hover:bg-gray-100 p-1 transition-colors"
          >
            <UserCircleIcon className="h-8 w-8 text-gray-700" />
          </button>

          {/* Dropdown Menu */}
          {isDropdownOpen && (
            <div className="absolute right-0 mt-2 w-56 bg-white rounded-xl shadow-lg border border-gray-100 py-2 z-50">
              {/* User Info */}
              {user && (
                <div className="px-4 py-3 border-b border-gray-100">
                  <p className="text-sm font-medium text-gray-900 truncate">{user.fullname || 'User'}</p>
                  <p className="text-xs text-gray-500 truncate">{user.job}</p>
                </div>
              )}

              {/* Menu Items */}
              <div className="py-1">
                <button
                  onClick={handleLogout}
                  className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-red-600 hover:bg-red-50 transition-colors"
                >
                  <ArrowRightOnRectangleIcon className="h-5 w-5" />
                  <span>Đăng xuất</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Cụm 4: Icons cho Mobile */}
      <div className="md:hidden flex items-center space-x-2 ml-auto">
        <button
          onClick={showInProgressToast}
          className="rounded-full p-2 text-gray-700 hover:bg-gray-100"
        >
          <MagnifyingGlassIcon className="h-6 w-6" />
        </button>
        <Link
          to="/settings/notifications"
          className="rounded-full p-2 text-gray-700 hover:bg-gray-100"
          aria-label="Notifications"
        >
          <BellIcon className="h-6 w-6" />
        </Link>

        {/* Mobile Avatar Dropdown */}
        <div className="relative">
          <button
            onClick={() => setIsDropdownOpen(!isDropdownOpen)}
            className="rounded-full p-2 text-gray-700 hover:bg-gray-100"
          >
            <UserCircleIcon className="h-6 w-6 text-gray-700" />
          </button>

          {/* Mobile Dropdown Menu */}
          {isDropdownOpen && (
            <div className="absolute right-0 top-full mt-2 w-56 bg-white rounded-xl shadow-lg border border-gray-100 py-2 z-[100]">
              {user && (
                <div className="px-4 py-3 border-b border-gray-100">
                  <p className="text-sm font-medium text-gray-900 truncate">{user.fullname || 'User'}</p>
                  <p className="text-xs text-gray-500 truncate">{user.job}</p>
                </div>
              )}
              <div className="py-1">
                <button
                  onClick={handleLogout}
                  className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-red-600 hover:bg-red-50 transition-colors"
                >
                  <ArrowRightOnRectangleIcon className="h-5 w-5" />
                  <span>Đăng xuất</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

    </header>
  );
}