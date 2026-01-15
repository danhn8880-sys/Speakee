import { MicrophoneIcon, LightBulbIcon } from '@heroicons/react/24/solid';

interface ChatFooterProps {
  onStartRecording: () => void;
  onToggleHint: () => void;
}

export default function ChatFooter({ onStartRecording, onToggleHint }: ChatFooterProps) {
  return (
    <footer className="flex items-center justify-between p-3
                     bg-white border-t border-gray-200
                     sticky bottom-0
                     md:static md:justify-center md:py-6 md:border-t-0">
      
      {/* Ẩn trên desktop */}
      <button
        onClick={onToggleHint}
        className="p-3 rounded-full text-yellow-600 bg-yellow-100/70
                   hover:bg-yellow-200 ml-2.5 translate-y-2.5
                   md:hidden"
      >
        <LightBulbIcon className="w-5 h-5" />
      </button>

      <button
        onClick={onStartRecording}
        className="p-4 md:p-5 rounded-full text-white
                   bg-gradient-to-r from-orange-500 to-pink-500
                   md:from-pink-400 md:via-orange-400 md:to-yellow-400
                   shadow-lg md:shadow-xl
                   transform transition-transform hover:scale-105 
                   mr-4 translate-y-1
                   md:mr-0 md:translate-y-0"
      >
        <MicrophoneIcon className="w-7 h-7" />
      </button>

      {/* Ẩn trên desktop */}
      <div className="w-10 md:hidden"></div>
      
    </footer>
  );
}