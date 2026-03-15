/**
 * useWebSocket Hook - Quản lý WebSocket conversation
 */
import { Message } from "@/pages/ScenarioPage";
import { ConversationHandlers, ConversationService } from "@/services/conversationService";
import { scenarioApi } from "@/services/scenarioService";
import { ScenarioData } from "@/types/conversation";
import { useCallback, useEffect, useRef, useState } from "react";

interface UseWebSocketOptions {
    sessionId: number | null;
    scenarioId: string | undefined;
    autoConnect?: boolean;
}

interface UseWebSocketReturn {
    connectionState: 'idle' | 'connecting' | 'connected' | 'disconnected' | 'failed';
    messages: Message[];
    isRecording: boolean;
    isAiSpeaking: boolean;
    error: string | null;
    startRecording: () => Promise<void>;
    stopRecording: () => void;
    cancelRecording: () => void;
    connect: () => Promise<void>;
    disconnect: () => void;
    startConversation: () => Promise<void>;
    setMessages: (messages: Message[]) => void;
    // Task completion
    completedTasks: string[];
    expectedTasks: string[];
    // Scenario details
    scenarioData: ScenarioData | null;
}

export function useWebSocket({
    sessionId,
    scenarioId,
    autoConnect = false,
}: UseWebSocketOptions): UseWebSocketReturn {
    const [connectionState, setConnectionState] = useState<'idle' | 'connecting' | 'connected' | 'disconnected' | 'failed'>('idle');
    const [messages, setMessages] = useState<Message[]>([]);
    const [isRecording, setIsRecording] = useState(false);
    const [isAiSpeaking, setIsAiSpeaking] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [scenarioData, setScenarioData] = useState<ScenarioData | null>(null);
    const [completedTasks, setCompletedTasks] = useState<string[]>([]);

    const conversationServiceRef = useRef<ConversationService | null>(null);
    const mediaRecorderRef = useRef<MediaRecorder | null>(null);
    const audioChunksRef = useRef<Blob[]>([]);
    const pendingUserAudioRef = useRef<string | null>(null); // Store audio URL for user message
    const currentAiMessageRef = useRef<string>("");
    const streamingBatchRef = useRef<number>(0);

    // Get WebSocket URL base (protocol + host + port, no path)
    const getWebSocketUrl = () => {
        const isProd =
            typeof import.meta.env.VITE_PRODUCTION === 'string'
            ? import.meta.env.VITE_PRODUCTION.toLowerCase() === 'true'
            : import.meta.env.PROD;

        let baseUrl = isProd
            ? import.meta.env.VITE_WEBSOCKET_URL_PRODUCTION
            : import.meta.env.VITE_WEBSOCKET_URL_DEV;
        console.log("[useWebSocket] WebSocket URL:", baseUrl);
        return baseUrl;
    };

    // Load scenario data
    useEffect(() => {
        if (!scenarioId) return;
        
        (async () => {
            try {
                const response = await scenarioApi.getById(Number(scenarioId));
                if (response?.is_successful && response.data) {
                    const data = response.data;
                    setScenarioData({
                        title: data.title,
                        ai_role: data.ai_role,
                        user_role: data.user_role,
                        extra_description: data.extra_description || "",
                        expected_result: data.expected_result || []
                    });
                }
            } catch (error) {
                console.error("[useWebSocket] Failed to load scenario data:", error);
            }
        })();
    }, [scenarioId]);

    // Initialize connection
    const connect = useCallback(async () => {
        if (!sessionId) {
            console.warn("[useWebSocket] Cannot connect - missing sessionId");
            return;
        }

        try {
            setConnectionState("connecting");
            setError(null);

            const baseUrl = getWebSocketUrl();
            // Build WebSocket URL: baseUrl + /be/v1/conversation/ws/conversation/{sessionId}
            const wsUrl = `${baseUrl}/conversation/ws/conversation/${sessionId}`;
            console.log("[useWebSocket] Connecting to:", wsUrl);

            const handlers: ConversationHandlers = {
                onConnected: (sessionId) => {
                    console.log("[useWebSocket] Connected, session:", sessionId);
                    setConnectionState("connected");
                },
                onAiResponse: (content: string, timestamp: string) => {
                    console.log("[useWebSocket] Received AI response:", content.substring(0, 50));
                    setMessages((prev) => {
                        const newMessage: Message = {
                            id: `ai-${Date.now()}`,
                            text: content,
                            sender: "ai",
                            status: "sent",
                        };
                        return [...prev, newMessage];
                    });
                },
                onTranscript: (content: string, _timestamp: string) => {
                    console.log("[useWebSocket] Received transcript:", content);
                    setMessages((prev) => {
                        console.log("[useWebSocket] Current messages before transcript:", prev.map(m => ({id: m.id, sender: m.sender, status: m.status})));
                        
                        // Find the transcripting user message
                        const userMsgIndex = prev.findIndex(
                            (msg) => msg.sender === "user" && msg.status === "transcripting"
                        );
                        console.log("[useWebSocket] Found user message at index:", userMsgIndex);
                        
                        // Get pending audio URL and clear it
                        const audioUrl = pendingUserAudioRef.current || undefined;
                        pendingUserAudioRef.current = null;
                        
                        // Remove any existing AI thinking bubble first
                        let filteredMessages = prev.filter(msg => msg.id !== "ai-thinking");
                        
                        if (userMsgIndex !== -1) {
                            // Update user message with transcript and audio
                            filteredMessages = filteredMessages.map((msg, idx) => 
                                idx === userMsgIndex 
                                    ? { ...msg, text: content, status: "sent" as const, audioUrl }
                                    : msg
                            );
                        } else {
                            // Fallback: user message not found in transcripting state, just add transcript as new user message
                            console.warn("[useWebSocket] No transcripting user message found, adding transcript directly");
                            filteredMessages = [...filteredMessages, {
                                id: `user-transcript-${Date.now()}`,
                                text: content,
                                sender: "user" as const,
                                status: "sent" as const,
                                audioUrl,
                            }];
                        }
                        
                        // Add AI thinking bubble
                        console.log("[useWebSocket] Adding AI thinking bubble");
                        return [
                            ...filteredMessages,
                            {
                                id: "ai-thinking",
                                text: "",
                                sender: "ai" as const,
                                status: "processing" as const,
                            }
                        ];
                    });
                },
                onStatus: (content: string) => {
                    console.log("[useWebSocket] Status:", content);
                    
                    // Khi nhận "Thinking..." -> Thêm AI thinking bubble
                    if (content === "Thinking...") {
                        setMessages((prev) => {
                            // Remove any existing AI thinking bubble first
                            const filteredMessages = prev.filter(msg => msg.id !== "ai-thinking");
                            // Add AI thinking bubble
                            console.log("[useWebSocket] Adding AI thinking bubble on Thinking status");
                            return [
                                ...filteredMessages,
                                {
                                    id: "ai-thinking",
                                    text: "",
                                    sender: "ai" as const,
                                    status: "processing" as const,
                                }
                            ];
                        });
                    }
                },
                onNotRelevant: (message: string, explanation: string, guidance: string) => {
                    console.log("[useWebSocket] Not relevant:", message);
                    setMessages((prev) => [...prev, {
                        id: `ai-${Date.now()}`,
                        text: guidance || message,
                        sender: "ai",
                        status: "sent",
                    }]);
                    setIsAiSpeaking(false);
                },
                onSuggestion: (content: string, timestamp: string) => {
                    console.log("[useWebSocket] Received suggestion:", content);
                    setMessages((prev) => {
                        // Tìm message AI gần nhất và thêm suggestion vào đó
                        const lastAiMessageIndex = prev.length - 1;
                        if (lastAiMessageIndex >= 0 && prev[lastAiMessageIndex].sender === "ai") {
                            return [
                                ...prev.slice(0, -1),
                                {
                                    ...prev[lastAiMessageIndex],
                                    suggestion: content,
                                },
                            ];
                        }
                        // Nếu không có AI message, tạo message mới cho suggestion
                        return [...prev, {
                            id: `suggestion-${Date.now()}`,
                            text: "",
                            sender: "ai",
                            status: "sent",
                            suggestion: content,
                        }];
                    });
                },
                // Mới: xử lý streaming từng câu (text hiển thị dạng stream)
                onStreamingStart: (_totalSentences: number) => {
                    console.log("[useWebSocket] Streaming started");
                    setIsAiSpeaking(true);
                    // Increment batch counter to ensure unique IDs for each streaming session
                    streamingBatchRef.current += 1;
                    currentAiMessageRef.current = "";
                    // NOTE: Không xóa thinking bubble ở đây, sẽ xóa khi sentence_chunk đầu tiên đến
                },
                onSentenceChunk: (rawText: string, audioBase64: string, index: number, _total: number, _isLast: boolean) => {
                    const text = rawText.trim(); 
                    console.log(`[useWebSocket] Sentence chunk ${index + 1}: "${text.substring(0, 30)}..." (len: ${text.length})`);

                    // Xóa thinking bubble khi câu đầu tiên đến
                    if (index === 0) {
                        console.log("[useWebSocket] Removing thinking bubble on first sentence");
                        setMessages((prev) => prev.filter(msg => msg.id !== "ai-thinking"));
                    }

                    // Guard against empty text to prevent ghost bubbles
                    if (!text) {
                         console.warn("[useWebSocket] Received empty text chunk, skipping bubble creation");
                         return;
                    }

                    // Generate a unique ID using timestamp to guarantee NO duplicates
                    const msgId = `ai-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

                    // Create audio data URL for replay
                    const audioUrl = audioBase64 ? `data:audio/wav;base64,${audioBase64}` : undefined;

                    // Add message immediately with empty text (streaming status)
                    setMessages((prev) => [
                        ...prev,
                        {
                            id: msgId,
                            text: "",
                            sender: "ai",
                            status: "streaming",
                            audioUrl, // Store for replay
                        }
                    ]);

                    // Typewriter effect - stream characters one by one
                    let charIndex = 0;
                    const streamInterval = setInterval(() => {
                        charIndex++;
                        const currentText = text.slice(0, charIndex);
                        
                        setMessages((prev) => 
                            prev.map((msg) => {
                                if (msg.id === msgId) {
                                    // Check if done
                                    if (charIndex >= text.length) {
                                        clearInterval(streamInterval);
                                        return { ...msg, text: text, status: "sent" };
                                    }
                                    return { ...msg, text: currentText };
                                }
                                return msg;
                            })
                        );
                    }, 40); // 40ms per character for smooth typewriter effect
                },
                onStreamingEnd: (totalBytes: number) => {
                    console.log("[useWebSocket] Streaming ended, total bytes:", totalBytes);
                    setIsAiSpeaking(false);
                },
                onAudioStart: (format: string, sampleRate: number, size: number) => {
                    console.log("[useWebSocket] Audio start:", format, sampleRate, size);
                },
                onAudioChunk: (chunk: ArrayBuffer) => {
                    // Audio chunks are handled internally by ConversationService
                },
                onAudioEnd: () => {
                    console.log("[useWebSocket] Audio end");
                },
                onStartConversationAck: (sessionId: number) => {
                    console.log("[useWebSocket] Start conversation acknowledged");
                },
                onError: (errorMsg: string) => {
                    console.error("[useWebSocket] Error:", errorMsg);
                    setError(errorMsg);
                    setConnectionState("failed");
                    setIsAiSpeaking(false);
                },
                onTaskCompleted: (newlyCompleted: string[], allCompleted: string[], _totalTasks: number, _explanation?: string) => {
                    console.log("[useWebSocket] Task completed:", newlyCompleted);
                    setCompletedTasks(allCompleted);
                },
            };

            conversationServiceRef.current = new ConversationService(wsUrl, handlers);
            await conversationServiceRef.current.connect();
            
        } catch (err) {
            console.error("[useWebSocket] Connection error:", err);
            const errorMessage = err instanceof Error ? err.message : "Connection failed";
            setError(errorMessage);
            setConnectionState("failed");
        }
    }, [sessionId]);

    // Disconnect
    const disconnect = useCallback(() => {
        if (conversationServiceRef.current) {
            conversationServiceRef.current.close();
            conversationServiceRef.current = null;
        }
        setConnectionState("disconnected");
    }, []);

    // Start conversation
    const startConversation = useCallback(async () => {
        if (conversationServiceRef.current && conversationServiceRef.current.isConnected()) {
            console.log("[useWebSocket] Starting conversation...");
            
            // Unlock audio for mobile browsers (MUST be called from user gesture)
            const unlocked = await conversationServiceRef.current.unlockAudio();
            console.log("[useWebSocket] Audio unlocked:", unlocked);
            
            conversationServiceRef.current.sendStartConversation();
        } else {
            console.warn("[useWebSocket] Cannot start conversation - not connected");
        }
    }, []);

    // Start recording
    const startRecording = useCallback(async () => {
        // Show recording UI immediately
        setIsRecording(true);
        
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            const mediaRecorder = new MediaRecorder(stream, {
                mimeType: 'audio/webm;codecs=opus'
            });

            audioChunksRef.current = [];
            
            mediaRecorder.ondataavailable = (event) => {
                console.log(`[useWebSocket] ondataavailable: ${event.data.size} bytes`);
                if (event.data && event.data.size > 0) {
                    audioChunksRef.current.push(event.data);
                    console.log(`[useWebSocket] Audio chunk added, total chunks: ${audioChunksRef.current.length}, total size: ${audioChunksRef.current.reduce((sum, chunk) => sum + chunk.size, 0)} bytes`);
                }
            };

            // Store stream reference for cleanup
            (mediaRecorder as any)._stream = stream;

            // Start with timeslice to get data periodically
            mediaRecorder.start(100); // Get data every 100ms
            mediaRecorderRef.current = mediaRecorder;

            console.log("[useWebSocket] Recording started with 100ms timeslice");
        } catch (error) {
            console.error("[useWebSocket] Error starting recording:", error);
            setError("Failed to access microphone");
            setIsRecording(false); // Reset on error
        }
    }, []);

    // Stop recording
    const stopRecording = useCallback(() => {
        if (mediaRecorderRef.current && isRecording) {
            console.log(`[useWebSocket] Stopping recording, current chunks: ${audioChunksRef.current.length}`);
            
            const recorder = mediaRecorderRef.current;
            
            // Wait for ondataavailable to be called after stop
            const handleStop = () => {
                // Create audio blob and send
                const totalSize = audioChunksRef.current.reduce((sum, chunk) => sum + chunk.size, 0);
                console.log(`[useWebSocket] Creating blob from ${audioChunksRef.current.length} chunks, total size: ${totalSize} bytes`);
                
                const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
                console.log(`[useWebSocket] Created blob: ${audioBlob.size} bytes`);

                // Convert WebM to WAV for proper duration in progress bar
                const convertToWav = async (webmBlob: Blob): Promise<string> => {
                    const audioContext = new AudioContext();
                    const arrayBuffer = await webmBlob.arrayBuffer();
                    const audioBuffer = await audioContext.decodeAudioData(arrayBuffer);
                    
                    // Create WAV from AudioBuffer
                    const numChannels = audioBuffer.numberOfChannels;
                    const sampleRate = audioBuffer.sampleRate;
                    const length = audioBuffer.length * numChannels * 2; // 16-bit samples
                    const wavBuffer = new ArrayBuffer(44 + length);
                    const view = new DataView(wavBuffer);
                    
                    // WAV header
                    const writeString = (offset: number, str: string) => {
                        for (let i = 0; i < str.length; i++) {
                            view.setUint8(offset + i, str.charCodeAt(i));
                        }
                    };
                    
                    writeString(0, 'RIFF');
                    view.setUint32(4, 36 + length, true);
                    writeString(8, 'WAVE');
                    writeString(12, 'fmt ');
                    view.setUint32(16, 16, true);
                    view.setUint16(20, 1, true);
                    view.setUint16(22, numChannels, true);
                    view.setUint32(24, sampleRate, true);
                    view.setUint32(28, sampleRate * numChannels * 2, true);
                    view.setUint16(32, numChannels * 2, true);
                    view.setUint16(34, 16, true);
                    writeString(36, 'data');
                    view.setUint32(40, length, true);
                    
                    // Write audio data
                    let offset = 44;
                    for (let i = 0; i < audioBuffer.length; i++) {
                        for (let ch = 0; ch < numChannels; ch++) {
                            const sample = audioBuffer.getChannelData(ch)[i];
                            const intSample = Math.max(-1, Math.min(1, sample)) * 0x7FFF;
                            view.setInt16(offset, intSample, true);
                            offset += 2;
                        }
                    }
                    
                    const wavBlob = new Blob([wavBuffer], { type: 'audio/wav' });
                    await audioContext.close();
                    
                    return new Promise((resolve) => {
                        const reader = new FileReader();
                        reader.onloadend = () => resolve(reader.result as string);
                        reader.readAsDataURL(wavBlob);
                    });
                };

                // Convert and save for replay
                convertToWav(audioBlob).then((wavDataUrl) => {
                    pendingUserAudioRef.current = wavDataUrl;
                    console.log("[useWebSocket] Converted to WAV and saved for replay");
                }).catch((err) => {
                    console.error("[useWebSocket] Failed to convert to WAV:", err);
                    // Fallback: use WebM directly
                    const reader = new FileReader();
                    reader.onloadend = () => {
                        pendingUserAudioRef.current = reader.result as string;
                    };
                    reader.readAsDataURL(audioBlob);
                });

                // Send audio to backend
                if (conversationServiceRef.current && conversationServiceRef.current.isConnected()) {
                    conversationServiceRef.current.sendAudio(audioBlob);
                    console.log("[useWebSocket] Audio sent to backend");
                    
                    // Add user message with 'transcripting' status
                    setMessages((prev) => [...prev, {
                        id: `user-${Date.now()}`,
                        text: "",
                        sender: "user",
                        status: "transcripting",
                    }]);
                } else {
                    console.error("[useWebSocket] Cannot send audio - conversation service not connected");
                }

                audioChunksRef.current = [];
            };
            
            // Set up handler before stopping
            if (recorder.state === 'recording') {
                const stream = (recorder as any)._stream;
                recorder.onstop = () => {
                    // Stop stream tracks
                    if (stream) {
                        stream.getTracks().forEach((track: MediaStreamTrack) => track.stop());
                    }
                    // Small delay to ensure all data is available
                    setTimeout(handleStop, 100);
                };
            }
            
            recorder.stop();
            setIsRecording(false);
        }
    }, [isRecording]);

    // Cancel recording
    const cancelRecording = useCallback(() => {
        if (mediaRecorderRef.current) {
            mediaRecorderRef.current.stop();
            mediaRecorderRef.current = null;
        }
        setIsRecording(false);
        audioChunksRef.current = [];
    }, []);

    // Auto-connect
    useEffect(() => {
        // Clear state on sessionId change to prevent stale data
        setMessages([]);
        setCompletedTasks([]);
        setError(null);

        if (!sessionId) {
            return;
        }

        if (autoConnect && sessionId) {
            connect();
        }
        return () => {
            disconnect();
        };
    }, [autoConnect, sessionId, connect, disconnect]);

    return {
        connectionState,
        messages,
        isRecording,
        isAiSpeaking,
        error,
        startRecording,
        stopRecording,
        cancelRecording,
        connect,
        disconnect,
        startConversation,
        setMessages,
        // Task completion
        completedTasks,
        expectedTasks: scenarioData?.expected_result || [],
        // Scenario details
        scenarioData,
    };
}

