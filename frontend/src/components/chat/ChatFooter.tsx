import { MicrophoneIcon, LightBulbIcon, CheckCircleIcon } from '@heroicons/react/24/solid';

interface ChatFooterProps {
  onStartRecording: () => void;
  onToggleHint: () => void;
  onToggleTask?: () => void;
}

export default function ChatFooter({ onStartRecording, onToggleHint, onToggleTask }: ChatFooterProps) {
  return (
    <footer className="flex items-center justify-between p-3
                     bg-white border-t border-gray-200
                     sticky bottom-0
                     md:static md:justify-center md:py-6 md:border-t-0">

      {/* Nút Hint - Ẩn trên desktop */}
      <button
        onClick={onToggleHint}
        className="p-3 rounded-full text-yellow-600 bg-yellow-100/70
                   hover:bg-yellow-200 md:hidden"
      >
        <LightBulbIcon className="w-5 h-5" />
      </button>

      {/* Nút Mic - Ở giữa (được đẩy ra giữa bởi justify-between nếu có 3 phần tử) */}
      <button
        onClick={onStartRecording}
        className="p-4 md:p-5 rounded-full text-white
                   bg-gradient-to-r from-orange-500 to-pink-500
                   md:from-pink-400 md:via-orange-400 md:to-yellow-400
                   shadow-lg md:shadow-xl
                   transform transition-transform hover:scale-105"
      >
        <MicrophoneIcon className="w-7 h-7" />
      </button>

      {/* Nút Task - Ẩn trên desktop */}
      <button
        onClick={onToggleTask}
        className="p-3 rounded-full text-green-600 bg-green-100/70
                   hover:bg-green-200 md:hidden"
      >
        <CheckCircleIcon className="w-5 h-5" />
      </button>

    </footer>
  );
}