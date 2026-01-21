/**
 * WebSocket Conversation Service - Đơn giản hơn WebRTC
 * Gửi/nhận text và audio qua WebSocket
 */
import { AudioQueuePlayer } from './audioPlayer';
export interface ConversationMessage {
    type: 'connected' | 'ai_response' | 'transcript' | 'status' | 'not_relevant' | 
          'audio_start' | 'audio_end' | 'start_conversation_ack' | 'error' | 'pong' | 'suggestion' |
          'ai_streaming_start' | 'ai_streaming_end' | 'sentence_chunk' | 'task_completed';
    content?: string;
    text?: string;
    audio_base64?: string;
    message?: string;
    explanation?: string;
    guidance?: string;
    timestamp?: string;
    format?: string;
    sample_rate?: number;
    size?: number;
    session_id?: number;
    error?: string;
    sentence_index?: number;
    total_sentences?: number;
    is_last?: boolean;
    total_audio_bytes?: number;
    // Task completion fields
    newly_completed_tasks?: string[];
    all_completed_tasks?: string[];
    total_tasks?: number;
}

export interface ConversationHandlers {
    onConnected?: (sessionId: number) => void;
    onAiResponse?: (content: string, timestamp: string) => void;
    onTranscript?: (content: string, timestamp: string) => void;
    onStatus?: (content: string) => void;
    onNotRelevant?: (message: string, explanation: string, guidance: string) => void;
    onSuggestion?: (content: string, timestamp: string) => void;
    onAudioStart?: (format: string, sampleRate: number, size: number) => void;
    onAudioChunk?: (chunk: ArrayBuffer) => void;
    onAudioEnd?: () => void;
    onStartConversationAck?: (sessionId: number) => void;
    onError?: (error: string) => void;
    // Mới: xử lý sentence chunk (text + audio cùng lúc)
    onSentenceChunk?: (text: string, audioBase64: string, index: number, total: number, isLast: boolean) => void;
    onStreamingStart?: (totalSentences: number) => void;
    onStreamingEnd?: (totalBytes: number) => void;
    // Task completion
    onTaskCompleted?: (newlyCompleted: string[], allCompleted: string[], totalTasks: number, explanation?: string) => void;
}

export class ConversationService {
    private ws: WebSocket | null = null;
    private url: string;
    private handlers: ConversationHandlers;
    private reconnectAttempts = 0;
    private maxReconnectAttempts = 5;
    private reconnectDelay = 1000;
    private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    private isIntentionallyClosed = false;
    
    // Audio buffer (cho legacy audio_start/end flow)
    private audioBuffer: Uint8Array[] = [];
    private isReceivingAudio = false;
    
    // Sentence queue (Text + Audio) để phát và hiển thị tuần tự
    private sentenceQueue: (
        | { type: 'chunk'; text: string; audioBase64: string; index: number; total: number; isLast: boolean }
        | { type: 'end'; totalBytes?: number }
    )[] = [];
    private isProcessingQueue = false;
    
    // AudioContext-based player for mobile compatibility
    private audioPlayer: AudioQueuePlayer;

    constructor(url: string, handlers: ConversationHandlers) {
        this.url = url;
        this.handlers = handlers;
        this.audioPlayer = new AudioQueuePlayer();
    }
    
    /**
     * Unlock audio playback - MUST be called from user gesture (click/tap)
     * Call this when user clicks "Start Conversation" button
     */
    async unlockAudio(): Promise<boolean> {
        return await this.audioPlayer.unlock();
    }
    
    // Queue sentence chunk (Text + Audio)
    private queueSentenceChunk(text: string, audioBase64: string, index: number, total: number, isLast: boolean): void {
        this.sentenceQueue.push({ type: 'chunk', text, audioBase64, index, total, isLast });
        console.log(`[ConversationService] Queued sentence ${index}, queue size: ${this.sentenceQueue.length}`);
        this.triggerQueueProcessing();
    }

    // Queue end signal
    private queueEndSignal(totalBytes?: number): void {
        this.sentenceQueue.push({ type: 'end', totalBytes });
        console.log(`[ConversationService] Queued end signal, queue size: ${this.sentenceQueue.length}`);
        this.triggerQueueProcessing();
    }

    private triggerQueueProcessing(): void {
         if (!this.isProcessingQueue) {
            this.processSentenceQueue();
        }
    }
    
    // Xử lý queue tuần tự: Hiển thị Text -> Phát Audio -> Xong -> Câu tiếp
    private processSentenceQueue(): void {
        if (this.sentenceQueue.length === 0) {
            this.isProcessingQueue = false;
            console.log('[ConversationService] Sentence queue empty, processing stopped');
            return;
        }
        
        this.isProcessingQueue = true;
        const currentItem = this.sentenceQueue.shift()!;
        
        // Handle End Signal
        if (currentItem.type === 'end') {
            console.log('[ConversationService] Processing end signal');
            if (this.handlers.onStreamingEnd && currentItem.totalBytes !== undefined) {
                this.handlers.onStreamingEnd(currentItem.totalBytes);
            }
            // Continue processing (should be empty, but just in case)
            this.processSentenceQueue();
            return;
        }

        // Handle Sentence Chunk
        // 1. Trigger hiển thị text ngay khi bắt đầu xử lý câu này
        if (this.handlers.onSentenceChunk) {
            console.log(`[ConversationService] Displaying sentence ${currentItem.index}: ${currentItem.text.substring(0, 20)}...`);
            this.handlers.onSentenceChunk(
                currentItem.text,
                currentItem.audioBase64,
                currentItem.index,
                currentItem.total,
                currentItem.isLast
            );
        }
        
        // 2. Phát Audio sử dụng AudioContext (mobile-compatible)
        if (!currentItem.audioBase64) {
            // Nếu không có audio, chuyển ngay sang câu tiếp
            setTimeout(() => this.processSentenceQueue(), 100);
            return;
        }

        // Use AudioContext-based player for mobile compatibility
        this.audioPlayer.playBase64Wav(currentItem.audioBase64)
            .then(() => {
                console.log(`[ConversationService] Sentence ${currentItem.index} audio ended -> Next`);
                this.processSentenceQueue();
            })
            .catch((error) => {
                console.error('[ConversationService] Audio play error:', error);
                // Still continue to next sentence even on error
                this.processSentenceQueue();
            });
    }

    connect(): Promise<void> {
        return new Promise((resolve, reject) => {
            try {
                this.isIntentionallyClosed = false;
                this.ws = new WebSocket(this.url);

                this.ws.onopen = () => {
                    console.log('[ConversationService] Connected');
                    this.reconnectAttempts = 0;
                    this.reconnectDelay = 1000;
                    resolve();
                };

                this.ws.onmessage = (event) => {
                    this.handleMessage(event);
                };

                this.ws.onerror = (error) => {
                    console.error('[ConversationService] Error:', error);
                    if (this.handlers.onError) {
                        this.handlers.onError('WebSocket connection error');
                    }
                    reject(new Error('WebSocket connection error'));
                };

                this.ws.onclose = (event) => {
                    console.log('[ConversationService] Connection closed:', event.code, event.reason);
                    
                    if (!this.isIntentionallyClosed) {
                        this.attemptReconnect();
                    }
                };
            } catch (error) {
                console.error('[ConversationService] Connection error:', error);
                reject(error);
            }
        });
    }

    private handleMessage(event: MessageEvent): void {
        if (event.data instanceof ArrayBuffer) {
            // Binary data = audio chunk
            if (this.isReceivingAudio) {
                this.audioBuffer.push(new Uint8Array(event.data));
                if (this.handlers.onAudioChunk) {
                    this.handlers.onAudioChunk(event.data);
                }
            }
        } else if (event.data instanceof Blob) {
            // Blob data = audio chunk
            if (this.isReceivingAudio) {
                const reader = new FileReader();
                reader.onload = () => {
                    if (reader.result instanceof ArrayBuffer) {
                        this.audioBuffer.push(new Uint8Array(reader.result));
                        if (this.handlers.onAudioChunk) {
                            this.handlers.onAudioChunk(reader.result);
                        }
                    }
                };
                reader.readAsArrayBuffer(event.data);
            }
        } else {
            // Text data = JSON message
            try {
                const message: ConversationMessage = JSON.parse(event.data);
                console.log('[ConversationService] Received message:', message.type);
                
                switch (message.type) {
                    case 'connected':
                        if (message.session_id && this.handlers.onConnected) {
                            this.handlers.onConnected(message.session_id);
                        }
                        break;
                    
                    case 'ai_response':
                        if (message.content && this.handlers.onAiResponse) {
                            this.handlers.onAiResponse(
                                message.content,
                                message.timestamp || new Date().toISOString()
                            );
                        }
                        break;
                    
                    case 'transcript':
                        if (message.content && this.handlers.onTranscript) {
                            this.handlers.onTranscript(
                                message.content,
                                message.timestamp || new Date().toISOString()
                            );
                        }
                        break;
                    
                    case 'status':
                        if (message.content && this.handlers.onStatus) {
                            this.handlers.onStatus(message.content);
                        }
                        break;
                    
                    case 'not_relevant':
                        if (this.handlers.onNotRelevant) {
                            this.handlers.onNotRelevant(
                                message.message || '',
                                message.explanation || '',
                                message.guidance || ''
                            );
                        }
                        break;
                    
                    case 'suggestion':
                        if (message.content && this.handlers.onSuggestion) {
                            this.handlers.onSuggestion(
                                message.content,
                                message.timestamp || new Date().toISOString()
                            );
                        }
                        break;
                    
                    case 'audio_start':
                        this.audioBuffer = [];
                        this.isReceivingAudio = true;
                        if (this.handlers.onAudioStart && message.format && message.sample_rate && message.size) {
                            this.handlers.onAudioStart(
                                message.format,
                                message.sample_rate,
                                message.size
                            );
                        }
                        break;
                    
                    case 'audio_end':
                        this.isReceivingAudio = false;
                        if (this.handlers.onAudioEnd) {
                            this.handlers.onAudioEnd();
                        }
                        // Combine all chunks and play
                        if (this.audioBuffer.length > 0) {
                            this.playAudio();
                        }
                        this.audioBuffer = [];
                        break;
                    
                    case 'start_conversation_ack':
                        if (message.session_id && this.handlers.onStartConversationAck) {
                            this.handlers.onStartConversationAck(message.session_id);
                        }
                        break;
                    
                    case 'error':
                        if (message.error && this.handlers.onError) {
                            this.handlers.onError(message.error);
                        }
                        break;
                    
                    case 'pong':
                        // Keep-alive response
                        break;
                    
                    // Mới: xử lý streaming từng câu với text + audio
                    case 'ai_streaming_start':
                        console.log('[ConversationService] AI streaming started');
                        // Reset queue state for new streaming session
                        this.sentenceQueue = [];
                        this.isProcessingQueue = false;
                        // Always call onStreamingStart (total_sentences may not be known in streaming mode)
                        if (this.handlers.onStreamingStart) {
                            this.handlers.onStreamingStart(message.total_sentences ?? 0);
                        }
                        break;
                    
                    case 'sentence_chunk':
                        console.log(`[ConversationService] Received sentence ${(message.sentence_index ?? 0) + 1}/${message.total_sentences}: ${message.text?.substring(0, 30)}...`);
                        
                        // Đẩy vào queue (cả Text + Audio) => sẽ trigger onSentenceChunk khi đến lượt
                        if (message.text && message.audio_base64) {
                            this.queueSentenceChunk(
                                message.text, 
                                message.audio_base64,
                                message.sentence_index ?? 0,
                                message.total_sentences ?? 1,
                                message.is_last ?? false
                            );
                        }
                        break;
                    
                    case 'ai_streaming_end':
                        console.log('[ConversationService] AI streaming ended, total bytes:', message.total_audio_bytes);
                        this.queueEndSignal(message.total_audio_bytes);
                        break;
                    
                    case 'task_completed':
                        console.log('[ConversationService] Task completed:', message.newly_completed_tasks);
                        if (this.handlers.onTaskCompleted) {
                            this.handlers.onTaskCompleted(
                                message.newly_completed_tasks || [],
                                message.all_completed_tasks || [],
                                message.total_tasks || 0,
                                message.explanation
                            );
                        }
                        break;
                }
            } catch (error) {
                console.error('[ConversationService] Error parsing message:', error);
            }
        }
    }

    private playAudio(): void {
        // Combine all audio chunks
        const totalLength = this.audioBuffer.reduce((sum, chunk) => sum + chunk.length, 0);
        const combined = new Uint8Array(totalLength);
        let offset = 0;
        for (const chunk of this.audioBuffer) {
            combined.set(chunk, offset);
            offset += chunk.length;
        }
        
        // Create blob and play
        const blob = new Blob([combined], { type: 'audio/wav' });
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        
        audio.play().then(() => {
            console.log('[ConversationService] Audio playback started');
            audio.onended = () => {
                URL.revokeObjectURL(url);
            };
        }).catch((error) => {
            console.error('[ConversationService] Error playing audio:', error);
            URL.revokeObjectURL(url);
        });
    }

    sendStartConversation(): void {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify({
                type: 'start_conversation'
            }));
        }
    }

    sendAudio(audioBlob: Blob): void {
        if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
            console.error('[ConversationService] Cannot send audio - connection not open');
            return;
        }
        
        console.log(`[ConversationService] Sending audio blob: ${audioBlob.size} bytes, type: ${audioBlob.type}`);
        
        // Send audio start signal
        this.ws.send(JSON.stringify({
            type: 'audio_start'
        }));
        console.log('[ConversationService] Sent audio_start signal');
        
        // Send audio in chunks
        const chunkSize = 8192; // 8KB chunks
        const reader = new FileReader();
        let offset = 0;
        let chunksSent = 0;
        
        reader.onload = () => {
            if (reader.result instanceof ArrayBuffer) {
                this.ws!.send(reader.result);
                chunksSent++;
                console.log(`[ConversationService] Sent audio chunk ${chunksSent}: ${reader.result.byteLength} bytes, offset: ${offset}`);
                offset += chunkSize;
                
                if (offset < audioBlob.size) {
                    const nextChunk = audioBlob.slice(offset, offset + chunkSize);
                    reader.readAsArrayBuffer(nextChunk);
                } else {
                    // All chunks sent, send audio end signal
                    console.log(`[ConversationService] All chunks sent (${chunksSent} chunks), sending audio_end`);
                    this.ws!.send(JSON.stringify({
                        type: 'audio_end'
                    }));
                }
            }
        };
        
        reader.onerror = (error) => {
            console.error('[ConversationService] Error reading audio blob:', error);
        };
        
        const firstChunk = audioBlob.slice(0, chunkSize);
        reader.readAsArrayBuffer(firstChunk);
    }

    sendPing(): void {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify({ type: 'ping' }));
        }
    }

    private attemptReconnect(): void {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('[ConversationService] Max reconnection attempts reached');
            if (this.handlers.onError) {
                this.handlers.onError('Failed to reconnect after maximum attempts');
            }
            return;
        }

        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
        
        console.log(`[ConversationService] Attempting to reconnect in ${delay}ms (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})`);

        this.reconnectTimer = setTimeout(() => {
            console.log('[ConversationService] Reconnecting...');
            this.connect().catch((error) => {
                console.error('[ConversationService] Reconnection failed:', error);
            });
        }, delay);
    }

    close(): void {
        console.log('[ConversationService] Closing connection intentionally');
        this.isIntentionallyClosed = true;
        
        if (this.reconnectTimer) {
            clearTimeout(this.reconnectTimer);
            this.reconnectTimer = null;
        }

        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }
    }

    isConnected(): boolean {
        return this.ws !== null && this.ws.readyState === WebSocket.OPEN;
    }
}

