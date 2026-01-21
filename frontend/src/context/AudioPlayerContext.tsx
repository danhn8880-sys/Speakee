import { createContext, useContext, useCallback, useRef, ReactNode } from 'react';

interface AudioPlayerContextType {
    // Phát audio với id duy nhất, tự động stop audio đang phát
    playAudio: (id: string, url: string, onEnded?: () => void) => Promise<void>;
    // Dừng audio với id cụ thể
    stopAudio: (id: string) => void;
    // Dừng tất cả audio (gọi khi session kết thúc)
    stopAllAudio: () => void;
    // Kiểm tra audio có đang phát không
    isPlaying: (id: string) => boolean;
    // Lấy id của audio đang phát hiện tại
    getCurrentPlayingId: () => string | null;
}

const AudioPlayerContext = createContext<AudioPlayerContextType | null>(null);

export function AudioPlayerProvider({ children }: { children: ReactNode }) {
    // Ref để lưu audio element hiện tại (singleton pattern)
    const audioRef = useRef<HTMLAudioElement | null>(null);
    // Ref để lưu id của audio đang phát
    const currentPlayingIdRef = useRef<string | null>(null);
    // Ref để lưu callback onEnded
    const onEndedCallbackRef = useRef<(() => void) | null>(null);

    const stopAudio = useCallback((id: string) => {
        if (audioRef.current && currentPlayingIdRef.current === id) {
            audioRef.current.pause();
            audioRef.current.currentTime = 0;
            currentPlayingIdRef.current = null;
            if (onEndedCallbackRef.current) {
                onEndedCallbackRef.current();
                onEndedCallbackRef.current = null;
            }
        }
    }, []);

    const stopAllAudio = useCallback(() => {
        if (audioRef.current) {
            audioRef.current.pause();
            audioRef.current.currentTime = 0;
            audioRef.current = null;
            currentPlayingIdRef.current = null;
            if (onEndedCallbackRef.current) {
                onEndedCallbackRef.current();
                onEndedCallbackRef.current = null;
            }
        }
    }, []);

    const playAudio = useCallback(async (id: string, url: string, onEnded?: () => void) => {
        // Stop audio đang phát nếu có (bao gồm cả audio của chính nó)
        if (audioRef.current) {
            audioRef.current.pause();
            audioRef.current.currentTime = 0;
            // Gọi callback của audio cũ nếu có
            if (onEndedCallbackRef.current) {
                onEndedCallbackRef.current();
                onEndedCallbackRef.current = null;
            }
        }

        // Nếu click vào audio đang phát -> chỉ stop (toggle behavior)
        if (currentPlayingIdRef.current === id) {
            currentPlayingIdRef.current = null;
            return;
        }

        // Tạo audio mới
        const audio = new Audio(url);
        audioRef.current = audio;
        currentPlayingIdRef.current = id;
        onEndedCallbackRef.current = onEnded || null;

        // Xử lý khi audio kết thúc
        audio.onended = () => {
            currentPlayingIdRef.current = null;
            if (onEndedCallbackRef.current) {
                onEndedCallbackRef.current();
                onEndedCallbackRef.current = null;
            }
        };

        audio.onerror = () => {
            currentPlayingIdRef.current = null;
            if (onEndedCallbackRef.current) {
                onEndedCallbackRef.current();
                onEndedCallbackRef.current = null;
            }
        };

        // Phát audio
        try {
            await audio.play();
        } catch (error) {
            console.error('Audio play error:', error);
            currentPlayingIdRef.current = null;
            if (onEndedCallbackRef.current) {
                onEndedCallbackRef.current();
                onEndedCallbackRef.current = null;
            }
        }
    }, []);

    const isPlaying = useCallback((id: string) => {
        return currentPlayingIdRef.current === id;
    }, []);

    const getCurrentPlayingId = useCallback(() => {
        return currentPlayingIdRef.current;
    }, []);

    return (
        <AudioPlayerContext.Provider value={{ playAudio, stopAudio, stopAllAudio, isPlaying, getCurrentPlayingId }}>
            {children}
        </AudioPlayerContext.Provider>
    );
}

export function useAudioPlayer() {
    const context = useContext(AudioPlayerContext);
    if (!context) {
        throw new Error('useAudioPlayer must be used within an AudioPlayerProvider');
    }
    return context;
}
