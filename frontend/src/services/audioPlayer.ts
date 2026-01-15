/**
 * AudioQueuePlayer - Sử dụng AudioContext để phát audio tuần tự
 * Giải quyết vấn đề autoplay policy trên mobile browsers
 */

export class AudioQueuePlayer {
    private audioContext: AudioContext | null = null;
    private isUnlocked = false;
    private currentSource: AudioBufferSourceNode | null = null;

    constructor() {
        this.initAudioContext();
    }

    private initAudioContext(): void {
        try {
            const AudioContextClass = window.AudioContext || (window as any).webkitAudioContext;
            if (AudioContextClass) {
                this.audioContext = new AudioContextClass();
                console.log('[AudioQueuePlayer] AudioContext initialized, state:', this.audioContext.state);
            }
        } catch (error) {
            console.error('[AudioQueuePlayer] Failed to create AudioContext:', error);
        }
    }

    /**
     * Unlock AudioContext - PHẢI gọi từ user gesture (click/tap)
     * Gọi method này khi user nhấn nút "Start Conversation" 
     */
    async unlock(): Promise<boolean> {
        if (this.isUnlocked) {
            console.log('[AudioQueuePlayer] Already unlocked');
            return true;
        }

        if (!this.audioContext) {
            this.initAudioContext();
        }

        if (!this.audioContext) {
            console.error('[AudioQueuePlayer] No AudioContext available');
            return false;
        }

        try {
            // Resume suspended context (required on mobile)
            if (this.audioContext.state === 'suspended') {
                await this.audioContext.resume();
                console.log('[AudioQueuePlayer] AudioContext resumed');
            }

            // Play a silent buffer to fully unlock on iOS Safari
            const silentBuffer = this.audioContext.createBuffer(1, 1, 22050);
            const source = this.audioContext.createBufferSource();
            source.buffer = silentBuffer;
            source.connect(this.audioContext.destination);
            source.start(0);

            this.isUnlocked = true;
            console.log('[AudioQueuePlayer] AudioContext unlocked successfully');
            return true;
        } catch (error) {
            console.error('[AudioQueuePlayer] Failed to unlock AudioContext:', error);
            return false;
        }
    }

    /**
     * Check if audio is unlocked and ready
     */
    isReady(): boolean {
        return this.isUnlocked && this.audioContext !== null && this.audioContext.state === 'running';
    }

    /**
     * Play base64 encoded WAV audio
     * Returns a Promise that resolves when playback ends
     */
    async playBase64Wav(base64Audio: string): Promise<void> {
        if (!this.audioContext) {
            console.error('[AudioQueuePlayer] No AudioContext');
            throw new Error('AudioContext not available');
        }

        // Ensure context is running
        if (this.audioContext.state === 'suspended') {
            await this.audioContext.resume();
        }

        try {
            // Decode base64 to ArrayBuffer
            const binaryString = atob(base64Audio);
            const bytes = new Uint8Array(binaryString.length);
            for (let i = 0; i < binaryString.length; i++) {
                bytes[i] = binaryString.charCodeAt(i);
            }
            const arrayBuffer = bytes.buffer;

            // Decode audio data
            const audioBuffer = await this.audioContext.decodeAudioData(arrayBuffer);

            // Play audio
            return new Promise((resolve, reject) => {
                if (!this.audioContext) {
                    reject(new Error('AudioContext lost'));
                    return;
                }

                // Stop any currently playing audio
                if (this.currentSource) {
                    try {
                        this.currentSource.stop();
                    } catch (e) {
                        // Ignore - source may have already stopped
                    }
                }

                const source = this.audioContext.createBufferSource();
                source.buffer = audioBuffer;
                source.connect(this.audioContext.destination);

                source.onended = () => {
                    console.log('[AudioQueuePlayer] Audio playback ended');
                    this.currentSource = null;
                    resolve();
                };

                this.currentSource = source;
                source.start(0);
                console.log('[AudioQueuePlayer] Audio playback started, duration:', audioBuffer.duration.toFixed(2), 's');
            });

        } catch (error) {
            console.error('[AudioQueuePlayer] Failed to play audio:', error);
            throw error;
        }
    }

    /**
     * Stop current playback
     */
    stop(): void {
        if (this.currentSource) {
            try {
                this.currentSource.stop();
                this.currentSource = null;
            } catch (e) {
                // Ignore
            }
        }
    }

    /**
     * Cleanup resources
     */
    dispose(): void {
        this.stop();
        if (this.audioContext) {
            this.audioContext.close();
            this.audioContext = null;
        }
        this.isUnlocked = false;
    }
}

// Singleton instance for global use
let audioPlayerInstance: AudioQueuePlayer | null = null;

export function getAudioPlayer(): AudioQueuePlayer {
    if (!audioPlayerInstance) {
        audioPlayerInstance = new AudioQueuePlayer();
    }
    return audioPlayerInstance;
}
