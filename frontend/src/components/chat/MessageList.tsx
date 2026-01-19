import { Message } from '@/pages/ScenarioPage';
import { UserCircleIcon } from '@heroicons/react/24/solid';
import { useEffect, useRef, useState, useCallback } from 'react';
import Logo from "@/assets/logo.png"
import { useAudioPlayer } from '@/context/AudioPlayerContext';

// Clickable bubble with smooth CSS animation progress bar (like YouTube)
function AudioBubble({
  id,
  children,
  audioUrl,
  isAi,
  className
}: {
  id: string;
  children: React.ReactNode;
  audioUrl?: string;
  isAi: boolean;
  className?: string;
}) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [duration, setDuration] = useState(0);
  const durationRef = useRef<number>(0);
  const { playAudio, getCurrentPlayingId } = useAudioPlayer();

  // Lấy duration từ audio URL
  useEffect(() => {
    if (!audioUrl) return;

    const audio = new Audio(audioUrl);
    audio.onloadedmetadata = () => {
      setDuration(audio.duration);
      durationRef.current = audio.duration;
    };

    return () => {
      audio.onloadedmetadata = null;
    };
  }, [audioUrl]);

  // Cập nhật isPlaying state dựa trên currentPlayingId
  // Sử dụng interval để theo dõi vì getCurrentPlayingId là ref
  useEffect(() => {
    if (!audioUrl) return;

    const checkPlayingStatus = () => {
      const currentId = getCurrentPlayingId();
      setIsPlaying(currentId === id);
    };

    // Check immediately
    checkPlayingStatus();

    // Poll every 100ms to catch state changes
    const interval = setInterval(checkPlayingStatus, 100);

    return () => clearInterval(interval);
  }, [id, audioUrl, getCurrentPlayingId]);

  const handleClick = useCallback(() => {
    if (!audioUrl) return;

    // playAudio sẽ tự động stop audio cũ và toggle nếu click vào audio đang phát
    playAudio(id, audioUrl, () => {
      setIsPlaying(false);
    });
  }, [id, audioUrl, playAudio]);

  const canPlay = !!audioUrl;

  return (
    <div
      onClick={canPlay ? handleClick : undefined}
      className={`relative overflow-hidden ${className} ${canPlay ? 'cursor-pointer' : ''}`}
    >
      {/* CSS Animation Progress Bar - 60fps smooth like YouTube */}
      <div
        className={`absolute top-0 left-0 h-full ${isAi
          ? 'bg-gradient-to-r from-pink-300/40 to-orange-300/40'
          : 'bg-white/25'
          }`}
        style={{
          width: isPlaying ? '100%' : '0%',
          transition: isPlaying
            ? `width ${duration}s linear`
            : 'width 0.15s ease-out',
        }}
      />
      <div className="relative z-10">
        {children}
      </div>
    </div>
  );
}

// Component MessageBubble
function MessageBubble({ msg }: { msg: Message }) {
  // AI thinking animation
  if (msg.sender === 'ai' && msg.status === 'processing') {
    return (
      <div className="flex flex-col items-start gap-2">
        <div className="flex items-end justify-start gap-1">
          <img src={Logo} alt="AI" className="z-10 w-6 h-6 translate-y-2 rounded-full shadow-sm" />
          <div className="max-w-[220px] sm:max-w-sm md:max-w-md p-3 rounded-xl bg-gray-100 text-gray-800">
            <div className="flex items-center gap-1">
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // AI bubble with audio
  if (msg.sender === 'ai') {
    return (
      <div className="flex flex-col items-start gap-2">
        <div className="flex items-end justify-start gap-1">
          <img src={Logo} alt="AI" className="z-10 w-6 h-6 translate-y-2 rounded-full shadow-sm" />
          <AudioBubble
            id={msg.id}
            audioUrl={msg.status === 'sent' ? msg.audioUrl : undefined}
            isAi={true}
            className="max-w-[220px] sm:max-w-sm md:max-w-md p-3 rounded-xl bg-gray-100 text-gray-800 hover:bg-gray-200/80 transition-colors"
          >
            <p className="text-sm leading-relaxed break-words whitespace-pre-wrap">{msg.text}</p>
          </AudioBubble>
        </div>
      </div>
    );
  }

  // User transcripting (đang phiên âm)
  if (msg.status === 'transcripting') {
    return (
      <div className="flex items-end justify-end">
        <div className="flex items-center gap-2 px-4 py-2 text-white shadow-md rounded-2xl bg-gradient-to-r from-orange-500 to-pink-500 md:from-pink-400 md:via-orange-400 md:to-yellow-400">
          <svg className="w-4 h-4 animate-pulse" fill="currentColor" viewBox="0 0 24 24">
            <path d="M12 2C10.3431 2 9 3.34315 9 5V12C9 13.6569 10.3431 15 12 15C13.6569 15 15 13.6569 15 12V5C15 3.34315 13.6569 2 12 2Z" />
            <path d="M6 10V12C6 15.3137 8.68629 18 12 18C15.3137 18 18 15.3137 18 12V10H20V12C20 16.4183 16.4183 20 12 20C7.58172 20 4 16.4183 4 12V10H6Z" />
            <path d="M11 21H13V24H11V21Z" />
          </svg>
          <span className="text-sm font-medium">Transcripting...</span>
        </div>
        <UserCircleIcon className="z-10 text-gray-300 translate-y-2 w-7 h-7" />
      </div>
    );
  }

  // User processing
  if (msg.status === 'processing') {
    return (
      <div className="flex items-end justify-end">
        <div className="flex items-center gap-2 px-4 py-2 text-white shadow-md rounded-2xl bg-gradient-to-r from-orange-500 to-pink-500 md:from-pink-400 md:via-orange-400 md:to-yellow-400">
          <svg className="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" /></svg>
          <span className="text-sm font-medium">Processing...</span>
        </div>
        <UserCircleIcon className="z-10 text-gray-300 translate-y-2 w-7 h-7" />
      </div>
    );
  }

  // User sent with audio
  if (msg.text && msg.status === 'sent') {
    return (
      <div className="flex items-end justify-end">
        <AudioBubble
          id={msg.id}
          audioUrl={msg.audioUrl}
          isAi={false}
          className="max-w-[220px] sm:max-w-sm md:max-w-md p-3 rounded-2xl bg-gradient-to-r from-orange-500 to-pink-500 md:from-pink-400 md:via-orange-400 md:to-yellow-400 text-white shadow-md hover:brightness-105 transition-all"
        >
          <p className="text-sm leading-relaxed break-words whitespace-pre-wrap">{msg.text}</p>
        </AudioBubble>
        <UserCircleIcon className="z-10 text-gray-300 translate-y-2 w-7 h-7" />
      </div>
    );
  }

  // Fallback user bubble
  return (
    <div className="flex items-end justify-end gap-1">
      <div className="max-w-[280px] sm:max-w-sm md:max-w-md p-3 rounded-2xl bg-gradient-to-r from-orange-500 to-pink-500 md:from-pink-400 md:via-orange-400 md:to-yellow-400 text-white shadow-md">
        <p className="text-sm leading-relaxed break-words whitespace-pre-wrap">{msg.text}</p>
      </div>
      <UserCircleIcon className="z-10 text-gray-300 translate-y-2 w-7 h-7" />
    </div>
  );
}

// Main component
export default function MessageList({ messages, isRecording = false }: { messages: Message[], isRecording?: boolean }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const prevMessageCountRef = useRef(0);
  const isRecordingRef = useRef(isRecording);

  // Update ref synchronously on every render
  isRecordingRef.current = isRecording;

  const lastMessage = messages[messages.length - 1];
  const lastMessageStatus = lastMessage?.status;

  // Scroll to bottom when new message is added
  useEffect(() => {
    const currentCount = messages.length;
    const prevCount = prevMessageCountRef.current;

    if (currentCount !== prevCount) {
      prevMessageCountRef.current = currentCount;

      requestAnimationFrame(() => {
        bottomRef.current?.scrollIntoView({
          behavior: currentCount - prevCount > 1 ? 'auto' : 'smooth',
          block: 'end'
        });
      });
    }
  }, [messages.length]);

  // Use ResizeObserver to detect when content height changes (text wrapping)
  useEffect(() => {
    const content = contentRef.current;
    const container = containerRef.current;
    if (!content || !container) return;

    let prevHeight = content.scrollHeight;

    const resizeObserver = new ResizeObserver(() => {
      // Skip during recording - handled by separate scroll logic
      if (isRecordingRef.current) return;

      const currentHeight = content.scrollHeight;

      // If height increased, scroll to bottom
      if (currentHeight > prevHeight) {
        prevHeight = currentHeight;

        // Quick scroll during streaming
        container.scrollTo({
          top: container.scrollHeight,
          behavior: 'auto'
        });
      }
    });

    resizeObserver.observe(content);

    return () => {
      resizeObserver.disconnect();
    };
  }, []); // Only setup once

  // Scroll when last message status changes to 'sent' (streaming complete)
  useEffect(() => {
    if (lastMessageStatus === 'sent' || lastMessageStatus === 'processing') {
      requestAnimationFrame(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
      });
    }
  }, [lastMessageStatus]);

  // Scroll on recording state change
  useEffect(() => {
    if (isRecording && containerRef.current) {
      // Wait for RecordingSheet animation to complete (75ms) before scrolling
      const timer = setTimeout(() => {
        containerRef.current?.scrollTo({
          top: containerRef.current.scrollHeight,
          behavior: 'auto'
        });
      }, 150);
      return () => clearTimeout(timer);
    }
  }, [isRecording]);

  return (
    <main
      ref={containerRef}
      style={{ overflowAnchor: 'none' }}
      className="flex-1 overflow-y-auto px-4 sm:px-6 py-4 space-y-4 min-h-0 pb-1"
    >
      {/* Content wrapper for ResizeObserver */}
      <div ref={contentRef} className="space-y-1">
        {messages.map((msg) => (
          <MessageBubble key={msg.id} msg={msg} />
        ))}
      </div>

      {/* Recording spacer for mobile - no transition for instant scroll */}
      <div
        className={`w-full flex-shrink-0 md:hidden ${isRecording ? 'h-[250px]' : 'h-0'}`}
      />

      {/* Scroll anchor */}
      <div ref={bottomRef} className="h-0 w-full" />
    </main>
  );
}