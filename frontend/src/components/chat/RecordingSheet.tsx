import { Fragment, useState, useEffect } from 'react';
import { Transition } from '@headlessui/react';
import { XMarkIcon, PaperAirplaneIcon, MicrophoneIcon } from '@heroicons/react/24/solid';

// Component Sóng âm
function Waveform() {
  const bars = [3, 5, 7, 6, 4, 5, 3, 6, 4, 7, 5, 4, 6, 5, 3]; 
  return (
    <div className="flex items-center justify-center h-8 gap-0.5">
      {bars.map((height, i) => (
        <div
          key={i}
          className={`w-1 rounded
                      bg-blue-500 md:bg-indigo-500
                      ${i > 7 ? 'opacity-30' : 'opacity-100'}`}
          style={{ 
            height: `${height * 3.5}px`,
            animation: `wave 1.2s ease-in-out ${i * 0.1}s infinite`,
          }}
        ></div>
      ))}
      <style>{`
        @keyframes wave {
          0%, 100% { transform: scaleY(0.5); }
          50% { transform: scaleY(1); }
        }
      `}</style>
    </div>
  );
}


interface RecordingSheetProps {
  isOpen: boolean;
  onCancel: () => void;
  onSend: () => void;
}

export default function RecordingSheet({ isOpen, onCancel, onSend }: RecordingSheetProps) {
  const [timer, setTimer] = useState(0);

  useEffect(() => {
    let interval: ReturnType<typeof setInterval>; 
    if (isOpen) {
      setTimer(0); 
      interval = setInterval(() => {
        setTimer((prev) => prev + 1);
      }, 1000);
    }
    return () => clearInterval(interval); 
  }, [isOpen]);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60); 
    const secs = (seconds % 60).toString().padStart(2, '0');
    return `${mins}:${secs}`;
  };

  return (
    <Transition
      show={isOpen}
      as={Fragment}
      enter="transition-transform duration-75 ease-out"
      enterFrom="translate-y-full"
      enterTo="translate-y-0"
      leave="transition-transform duration-200 ease-in"
      leaveFrom="translate-y-0"
      leaveTo="translate-y-full"
    >
      {/* Container ngoài - Desktop không dùng fixed left-0 right-0 */}
      <div className="fixed bottom-0 left-0 right-0 z-20 
                      bg-white/70 backdrop-blur-md
                      rounded-t-2xl shadow-[0_-4px_20px_rgba(0,0,0,0.25)]
                      pb-[env(safe-area-inset-bottom)]
                      md:static md:bg-transparent md:backdrop-blur-none
                      md:rounded-t-none md:shadow-none
                      md:pb-2">
        
        {/* Waveform - Trên cùng */}
        <div className="pt-2 pb-2 md:pb-3">
          <Waveform />
        </div>

        {/* Container cho khung bo tròn + Listening */}
        <div className="px-4 pb-3 flex flex-col items-center gap-3
                      md:px-0 md:pb-0">
          
          {/* Khung bo tròn - CHỈ 3 phần tử */}
          <div className="bg-white rounded-[32px] shadow-[0_4px_16px_rgba(0,0,0,0.12)] border border-gray-100 
                        px-8 pt-4 pb-2 flex items-center justify-between gap-8
                        md:px-6 md:py-3 md:gap-16 lg:gap-20">
            
            {/* Nút Hủy */}
            <button
              onClick={onCancel}
              className="flex flex-col items-center gap-1 text-red-500"
            >
              <div className="p-2.5 rounded-full bg-red-50 md:bg-pink-100/80">
                <XMarkIcon className="w-6 h-6" />
              </div>
              <span className="text-[10px] font-semibold">CANCEL</span>
            </button>

            {/* Cụm Micro và Timer */}
            <div className="flex flex-col items-center gap-1">
              <button
                className="p-4 rounded-full text-white
                           bg-gradient-to-r from-orange-500 to-pink-500
                           md:from-pink-400 md:via-orange-400 md:to-yellow-400
                           shadow-lg"
              >
                <MicrophoneIcon className="w-8 h-8" />
              </button>
              <p className="text-center text-sm text-gray-900 font-semibold">
                {formatTime(timer)}
              </p>
            </div>

            {/* Nút Gửi */}
            <button
              onClick={onSend}
              className="flex flex-col items-center gap-1 text-green-600"
            >
              <div className="p-2.5 rounded-full bg-green-50 md:bg-green-100/80">
                <PaperAirplaneIcon className="w-6 h-6" />
              </div>
              <span className="text-[10px] font-semibold">SEND</span>
            </button>
          </div>
          
          {/* Listening badge - NGOÀI khung bo tròn (dưới) */}
          <span className="hidden md:flex items-center px-3 py-1.5 text-xs font-semibold text-blue-700 bg-blue-100 rounded-full shadow-sm">
            <span className="inline-block w-1.5 h-1.5 mr-1.5 bg-blue-500 rounded-full animate-pulse"></span>
            Listening...
          </span>
        </div>
        
        {/* Placeholder mobile */}
        <div className="h-16 md:h-0"></div>
      </div>
    </Transition>
  );
}