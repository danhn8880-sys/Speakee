import { Outlet } from 'react-router-dom';
import Sidebar from '@/components/Sidebar';
import Header from '@/components/Header';
import BottomTabBar from '@/components/BottomTabBar';
import MobileMenu from '@/components/MobileMenu'; 
import { useState, useRef, UIEvent } from 'react';

export default function AppLayout() {
  // Giữ nguyên toàn bộ state và logic cũ
  const [isSidebarExpanded, setIsSidebarExpanded] = useState(true);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const [isTabBarVisible, setIsTabBarVisible] = useState(true);
  const lastScrollY = useRef(0);
  const scrollThreshold = 10; 
  const handleScroll = (e: UIEvent<HTMLElement>) => {
    const currentScrollY = e.currentTarget.scrollTop;
    if (Math.abs(currentScrollY - lastScrollY.current) < scrollThreshold) {
      return;
    } 
    if (currentScrollY <= scrollThreshold) {
      setIsTabBarVisible(true);
    }
    else if (currentScrollY > lastScrollY.current) {
      setIsTabBarVisible(false);
    }
    else {
      setIsTabBarVisible(true);
    }
    lastScrollY.current = currentScrollY;
  };

  const toggleSidebar = () => {
    setIsSidebarExpanded(!isSidebarExpanded);
  };
  
  const toggleMobileMenu = () => {
    setIsMobileMenuOpen(!isMobileMenuOpen);
  };

  return (
    <>
      {/* 1. Thêm nền xám vào đây */}
      <div className="flex flex-col h-screen">
        
        {/* Giữ nguyên Header */}
        <Header 
          toggleSidebar={toggleSidebar} 
          toggleMobileMenu={toggleMobileMenu} 
        />
  
        <div className="flex flex-1 overflow-hidden">
          
          {/* Giữ nguyên Sidebar */}
          <Sidebar isExpanded={isSidebarExpanded} />
          
          {/* 2. Xóa padding và background cũ ở đây */}
          <main 
            onScroll={handleScroll}
            className="flex-1 pb-24 overflow-y-auto md:pb-6"
          >
            {/* 3. Thêm container mới để bọc Outlet và áp dụng padding/max-width mới */}
            <div className="px-4 py-8 mx-auto max-w-7xl sm:px-6 lg:px-8">
              <Outlet />
            </div>
          </main>
        </div>

        {/* Giữ nguyên các component còn lại */}
        <BottomTabBar isVisible={isTabBarVisible} />
        <MobileMenu isOpen={isMobileMenuOpen} onClose={toggleMobileMenu} />
      </div>
    </>
  );
}