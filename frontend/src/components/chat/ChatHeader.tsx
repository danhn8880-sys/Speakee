import { XMarkIcon } from '@heroicons/react/24/solid';

interface ChatHeaderProps {
  onGoBack: () => void;
  onFinish?: () => void;
  title?: string; 
} 
import Logo from "@/assets/logo.png"

export default function ChatHeader({ onGoBack, onFinish, title }: ChatHeaderProps) {
  return (
    <header className="sticky top-0 z-10 flex items-center justify-between flex-shrink-0 px-4 py-3 border-b border-gray-200 bg-gradient-to-r from-pink-400 via-orange-400 to-yellow-400 backdrop-blur-md md:static md:z-auto md:border-b-0 md:px-8 md:py-2">
      
      <div className="flex flex-col gap-0.5 flex-1 min-w-0">
        {/* Dòng 1: Logo và tên app */}
        <div className="flex items-center gap-3">
          <img src={Logo} alt="App Icon" className="w-6 h-6 bg-white rounded-full p-1.5 md:w-7 md:h-7" />
          <span 
            className="font-bold 
                       text-[22px] leading-tight
                       text-white
                       md:text-xl"
          >
            Speakee
          </span>
        </div>
        
        {title && (
          <h2 className="text-[14px] font-bold text-white truncate translate-y-1
                         md:text-white/70 md:font-normal md:text-xs md:ml-10 md:translate-y-0">
            {title}
          </h2>
        )}
      </div>

      <div className="flex items-center gap-2">
        {onFinish && (
          <button
            onClick={onFinish}
            className="px-3 py-1.5 text-sm font-semibold text-red-600 bg-white border border-red-200 rounded-full shadow-sm hover:bg-red-50 active:scale-95 transition-all md:px-4 md:py-2"
          >
            Kết thúc
          </button>
        )}

        {/* NÚT QUAY LẠI (chỉ hiện mobile nếu không có nút Finish, hoặc cả hai) */}
        <button
          onClick={onGoBack}
          className="flex-shrink-0 p-2 text-gray-600 transition-colors bg-gray-100 rounded-full hover:bg-gray-200 md:text-orange-400 md:bg-white md:hover:bg-orange-50 md:shadow-md"
          aria-label="Trở lại trang chủ"
        >
          <XMarkIcon className="w-4 h-4 md:h-5 md:w-5" />
        </button>
      </div>
    </header>
  );
}