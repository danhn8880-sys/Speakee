import { useState, Fragment, useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Transition } from "@headlessui/react";
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

import ChatHeader from "@/components/chat/ChatHeader";
import MessageList from "@/components/chat/MessageList";
import ChatFooter from "@/components/chat/ChatFooter";
import RecordingSheet from "@/components/chat/RecordingSheet";
import HintSheet from "@/components/chat/HintSheet";
import TaskSheet from "@/components/chat/TaskSheet";
import SessionResumeModal from "@/components/SessionResumeModal";
import {
    LightBulbIcon,
    MicrophoneIcon,
    ChevronUpIcon,
    ChevronDownIcon,
    CheckCircleIcon,
    SparklesIcon,
    UserIcon,
    ChatBubbleLeftRightIcon,
} from "@heroicons/react/24/solid";

// import { mockScenarios, Scenario } from "@/data/scenarios";
import { useInitSession, useResumeSession, useCreateSession } from "@/hooks/useSession";
import { useWebSocket } from "@/hooks/useWebSocket";
import LoadingScreen from "@/components/LoadingScreen";
import { SessionResumeInfo } from "@/services/sessionService";
import { useAudioPlayer } from "@/context/AudioPlayerContext";

export interface Message {
    id: string;
    text: string;
    sender: "ai" | "user";
    status?: "sent" | "processing" | "recording" | "streaming" | "transcripting"; // 'streaming' = đang nhận text từng câu, 'transcripting' = đang phiên âm
    audioBlob?: Blob; // Lưu audio để gửi cho BE (optional - nếu cần)
    audioUrl?: string; // Data URL for audio replay
    isTranscript?: boolean; // Đánh dấu message này là transcript từ audio
    suggestion?: string; // Gợi ý từ AI
}


export default function ScenarioPage() {
    const navigate = useNavigate();

    const { id: scenarioId } = useParams();

    const [sessionId, setSessionId] = useState<number | null>(null);
    const [isHintOpen, setIsHintOpen] = useState(false);
    const [isTaskOpen, setIsTaskOpen] = useState(false);
    const [isSidebarHintExpanded, setIsSidebarHintExpanded] = useState(false);
    const [sessionError, setSessionError] = useState<string | null>(null);
    const [isReadyToStart, setIsReadyToStart] = useState(false);
    const [isConversationStarting, setIsConversationStarting] = useState(false);

    // Session resume flow state
    const [showResumeModal, setShowResumeModal] = useState(false);
    const [resumeInfo, setResumeInfo] = useState<SessionResumeInfo | null>(null);

    const { mutateAsync: initSession, isPending: isInitPending } = useInitSession();
    const { mutateAsync: resumeSession, isPending: isResumePending } = useResumeSession();
    const { mutateAsync: createSession, isPending: isCreatePending } = useCreateSession();

    const isPending = isInitPending || isResumePending || isCreatePending;

    // Helper to convert history from API to Message objects
    const convertHistoryToMessages = (history: any[]): Message[] => {
        return history.map((item, index) => ({
            id: `history-${index}-${Date.now()}`,
            text: item.content,
            sender: item.role === 'ai' ? 'ai' : 'user',
            status: 'sent',
            audioUrl: item.audio_url || undefined,
        }));
    };

    // Initialize session with resume flow
    useEffect(() => {
        console.log("init session with resume flow");

        if (!scenarioId) {
            setSessionError("Không tìm thấy ID kịch bản");
            return;
        }

        (async () => {
            try {
                const response = await initSession(Number(scenarioId));
                console.log("session init response", response);

                if (response.status === 'prompt_resume' && response.resume_info) {
                    // Show modal to ask user if they want to resume
                    setResumeInfo(response.resume_info);
                    setShowResumeModal(true);
                } else if ((response.status === 'new' || response.status === 'resumed') && response.session_id) {
                    // Session created or resumed (history included if resumed)
                    setSessionId(response.session_id);
                    if (response.history) {
                        setMessages(convertHistoryToMessages(response.history));
                    }
                    setSessionError(null);
                }
            } catch (error) {
                console.error('Failed to init session:', error);
                setSessionError("Không thể tạo session. Vui lòng thử lại.");
            }
        })();
    }, [scenarioId]);

    // Handle resume session
    const handleResumeSession = async () => {
        if (!resumeInfo) return;
        console.log("[ScenarioPage] User chose to RESUME session:", resumeInfo.session_id);
        try {
            const response = await resumeSession(resumeInfo.session_id);
            if (response.session_id) {
                setSessionId(response.session_id);
                // Set history (even if empty, to clear state)
                setMessages(convertHistoryToMessages(response.history || []));
                setShowResumeModal(false);
                setSessionError(null);
            }
        } catch (error) {
            console.error('Failed to resume session:', error);
            setSessionError("Không thể tiếp tục session. Vui lòng thử lại.");
        }
    };

    // Handle create new session (when user declines resume)
    const handleNewSession = async () => {
        if (!scenarioId) return;
        console.log("[ScenarioPage] User chose to started NEW session for scenario:", scenarioId);
        try {
            const response = await createSession(Number(scenarioId));
            if (response?.is_successful && response.data) {
                // Clear messages first to ensure fresh start
                setMessages([]);
                setSessionId(response.data.id);
                setShowResumeModal(false);
                setSessionError(null);
            }
        } catch (error) {
            console.error('Failed to create new session:', error);
            setSessionError("Không thể tạo session mới. Vui lòng thử lại.");
        }
    };

    // Use WebSocket hook for voice chat
    const {
        connectionState,
        messages,
        isRecording,
        isAiSpeaking,
        error: websocketError,
        startRecording,
        stopRecording,
        cancelRecording,
        connect,
        disconnect,
        startConversation,
        setMessages,
        completedTasks,
        expectedTasks,
        scenarioData,
    } = useWebSocket({
        sessionId,
        scenarioId,
        autoConnect: false, // Manual connect after session is created
    });

    // Audio player for stopping all audio on session end
    const { stopAllAudio } = useAudioPlayer();

    // Update document title when scenario data is available
    useEffect(() => {
        if (scenarioData?.title) {
            document.title = `${scenarioData.title} - Speakee`;
        } else {
            document.title = 'Cuộc hội thoại - Speakee';
        }

        // Cleanup: restore default title when leaving
        return () => {
            document.title = 'Speakee';
        };
    }, [scenarioData?.title]);

    // Auto-connect WebSocket when session is ready
    useEffect(() => {
        if (sessionId && !sessionError) {
            console.log('[ScenarioPage] Session ready, connecting WebSocket');
            connect();
        }
    }, [sessionId, sessionError, connect]);

    // Track khi WebSocket connected để hiển thị nút "Bắt đầu"
    useEffect(() => {
        if (connectionState === 'connected' && !isReadyToStart && messages.length === 0) {
            console.log('[ScenarioPage] WebSocket connected, ready to start');
            setIsReadyToStart(true);
        }
    }, [connectionState, isReadyToStart, messages.length]);

    // Tự động Bắt đầu cho các session được resume (đã có lịch sử chat)
    useEffect(() => {
        if (connectionState === 'connected' && !isConversationStarting && messages.length > 0) {
            console.log('[ScenarioPage] Resumed session with history, auto-starting conversation UI');
            setIsConversationStarting(true);
        }
    }, [connectionState, isConversationStarting, messages.length]);

    // Handler khi bấm nút "Bắt đầu"
    const handleStartConversation = async () => {
        // Prevent double-click/double-call
        if (isConversationStarting || !isReadyToStart) {
            console.log('[ScenarioPage] Conversation already started or starting, ignoring click');
            return;
        }

        console.log('[ScenarioPage] User clicked "Bắt đầu" - hiding overlay and showing chat');
        // 1. Ẩn overlay và hiển thị giao diện chat ngay
        setIsConversationStarting(true); // Track that user has clicked "Bắt đầu"
    };

    // Trigger AI to speak after UI has updated (overlay hidden, chat shown)
    useEffect(() => {
        if (isConversationStarting) {
            console.log('[ScenarioPage] isConversationStarting is true, triggering AI to speak');
            (async () => {
                try {
                    await startConversation();
                    console.log('[ScenarioPage] startConversation completed');
                } catch (error) {
                    console.error('[ScenarioPage] Error starting conversation:', error);
                    // Reset on error so user can try again
                    setIsConversationStarting(false);
                }
            })();
        }
    }, [isConversationStarting, startConversation]);

    // Determine if AI is typing/speaking based on last message
    // AI is "typing" if last message is from AI and status is "processing"
    const isAiTyping = (messages.length > 0 &&
        messages[messages.length - 1]?.sender === 'ai' &&
        (messages[messages.length - 1]?.status === 'processing' ||
            messages[messages.length - 1]?.status === 'streaming')) || isAiSpeaking;

    // Conversation has started (user clicked "Bắt đầu")
    const conversationStarted = isConversationStarting;


    if (isPending) return <LoadingScreen />;

    const error = sessionError || websocketError || null;

    if (error || !scenarioId) {
        return (
            <div className="flex flex-col w-full h-screen bg-white">
                <ChatHeader
                    onGoBack={() => navigate("/")}
                    title="Lỗi"
                />
                <div className="flex flex-col items-center justify-center flex-1 max-w-md p-4 mx-auto text-center">
                    <div className="flex items-center justify-center w-16 h-16 mb-4 bg-red-100 rounded-full">
                        <svg className="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                    </div>
                    <h2 className="mb-2 text-xl font-bold text-gray-800">
                        {error || "Không tìm thấy kịch bản"}
                    </h2>
                    {websocketError && (
                        <p className="mt-2 mb-4 text-sm text-gray-600">
                            {websocketError}
                        </p>
                    )}
                    <button
                        onClick={() => navigate("/")}
                        className="px-6 py-2 mt-4 text-white transition-all rounded-lg bg-gradient-to-r from-orange-500 to-pink-500 hover:from-orange-600 hover:to-pink-600"
                    >
                        Quay lại trang chủ
                    </button>
                </div>
            </div>
        );
    }

    // Show connection status
    const getConnectionStatus = () => {
        switch (connectionState) {
            case 'connecting':
                return 'Đang kết nối...';
            case 'connected':
                return 'Đã kết nối';
            case 'disconnected':
                return 'Đã ngắt kết nối';
            case 'failed':
                return 'Kết nối thất bại';
            default:
                return '';
        }
    };

    // Lấy gợi ý mới nhất từ các messages
    const latestSuggestion = messages
        .filter((m) => m.suggestion)
        .slice(-1)[0]?.suggestion;

    const handleFinishSession = () => {
        // Stop all playing audio first
        stopAllAudio();

        // Stop recording/connection if active
        if (isRecording) {
            stopRecording();
        }
        if (connectionState === 'connected') {
            disconnect();
        }
        // Navigate to feedback page
        if (sessionId) {
            navigate(`/feedback/${sessionId}`);
        } else {
            // Should not happen if flow is correct, but safe fallback
            navigate('/');
        }
    };

    return (
        <div className="flex flex-col w-full h-screen bg-white md:bg-gray-100 overflow-hidden">
            <ChatHeader
                onGoBack={() => navigate("/")}
                onFinish={handleFinishSession}
                title={`Voice Chat ${connectionState !== 'idle' ? `- ${getConnectionStatus()}` : ''}`}
            />

            {/* Connection Status Bar */}
            {connectionState === 'connecting' && (
                <div className="flex items-center justify-center w-full gap-2 px-4 py-2 border-b border-yellow-200 bg-yellow-50">
                    <div className="w-4 h-4 border-2 border-yellow-600 rounded-full animate-spin border-t-transparent"></div>
                    <span className="text-sm font-medium text-yellow-800">Đang tạo Session...</span>
                </div>
            )}
            {connectionState === 'failed' && (
                <div className="flex items-center justify-center w-full gap-2 px-4 py-2 border-b border-red-200 bg-red-50">
                    <svg className="w-4 h-4 text-red-600" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                    </svg>
                    <span className="text-sm font-medium text-red-800">Kết nối thất bại</span>
                </div>
            )}
            {connectionState === 'connected' && !isReadyToStart && (
                <div className="flex items-center justify-center w-full gap-2 px-4 py-2 border-b border-green-200 bg-green-50">
                    <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                    <span className="text-sm font-medium text-green-800">Đã kết nối - Sẵn sàng ghi âm</span>
                </div>
            )}

            {/* BODY - Thêm pb để tạo không gian cho nút micro */}
            <div className="flex flex-1 min-h-0 md:p-2 md:gap-2 md:pb-14">
                {/* KHUNG TRÁI - CHAT */}
                <div className="flex flex-col flex-1 bg-white overflow-hidden md:rounded-2xl md:shadow-lg md:relative">
                    {/* Overlay "Bắt đầu" khi WebSocket connected và chưa bấm "Bắt đầu" */}
                    {isReadyToStart && !isConversationStarting && (
                        <div className="absolute inset-0 z-50 flex items-center justify-center bg-white/98 backdrop-blur-md overflow-y-auto">
                            <div className="flex flex-col items-center max-w-2xl w-full gap-8 p-10 text-center animate-in fade-in zoom-in duration-500">
                                <div className="flex items-center justify-center w-20 h-20 bg-gradient-to-br from-green-400 to-emerald-500 rounded-2xl shadow-lg transform -rotate-3">
                                    <SparklesIcon className="w-10 h-10 text-white" />
                                </div>

                                <div className="space-y-4">
                                    <h3 className="text-3xl font-black text-transparent bg-clip-text bg-gradient-to-r from-gray-900 via-gray-800 to-gray-900 tracking-tight">
                                        {scenarioData?.title || "Thiết lập hoàn tất"}
                                    </h3>

                                    <div className="flex flex-wrap justify-center gap-3">
                                        <div className="flex items-center gap-2 px-4 py-2 bg-blue-50 text-blue-700 rounded-full text-sm font-semibold border border-blue-100">
                                            <UserIcon className="w-4 h-4" />
                                            <span>Bạn: {scenarioData?.user_role}</span>
                                        </div>
                                        <div className="flex items-center gap-2 px-4 py-2 bg-purple-50 text-purple-700 rounded-full text-sm font-semibold border border-purple-100">
                                            <SparklesIcon className="w-4 h-4" />
                                            <span>AI: {scenarioData?.ai_role}</span>
                                        </div>
                                    </div>

                                    {scenarioData?.extra_description && (
                                        <div className="p-5 bg-gray-50/50 rounded-2xl border border-gray-100 mt-4 text-left">
                                            <div className="flex items-center gap-2 mb-2 text-gray-500 text-xs font-bold uppercase tracking-wider">
                                                <ChatBubbleLeftRightIcon className="w-3 h-3" />
                                                Bối cảnh & Hướng dẫn
                                            </div>
                                            <p className="text-gray-600 text-sm leading-relaxed italic">
                                                "{scenarioData.extra_description}"
                                            </p>
                                        </div>
                                    )}
                                </div>

                                <div className="space-y-6 w-full pt-4">
                                    <div className="relative">
                                        <div className="absolute inset-0 flex items-center" aria-hidden="true">
                                            <div className="w-full border-t border-gray-100"></div>
                                        </div>
                                        <div className="relative flex justify-center">
                                            <span className="px-4 bg-white text-lg font-bold text-gray-900 border-2 border-green-500 rounded-full py-1">
                                                Bạn đã sẵn sàng chưa?
                                            </span>
                                        </div>
                                    </div>

                                    <button
                                        onClick={handleStartConversation}
                                        className="group relative w-full max-w-sm px-10 py-5 text-xl font-bold text-white transition-all overflow-hidden rounded-2xl bg-gradient-to-r from-pink-500 via-orange-500 to-yellow-500 hover:scale-[1.02] active:scale-[0.98] shadow-2xl hover:shadow-orange-200"
                                    >
                                        <span className="relative z-10 flex items-center justify-center gap-3">
                                            Bắt đầu trò chuyện
                                            <svg className="w-6 h-6 animate-bounce-x" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M14 5l7 7m0 0l-7 7m7-7H3" />
                                            </svg>
                                        </span>
                                        <div className="absolute inset-0 bg-white/20 transform -translate-x-full group-hover:translate-x-full transition-transform duration-700"></div>
                                    </button>
                                </div>
                            </div>
                        </div>
                    )}
                    <MessageList messages={messages} isRecording={isRecording} />

                    {/* Footer Mobile - Hiển thị sau khi conversation đã bắt đầu */}
                    <Transition
                        show={conversationStarted && !isRecording && !isAiTyping}
                        as="footer"
                        enter="transition-opacity duration-200"
                        enterFrom="opacity-0"
                        enterTo="opacity-100"
                        leave="transition-opacity duration-100"
                        leaveFrom="opacity-100"
                        leaveTo="opacity-0"
                    >
                        <div className="md:hidden">
                            <ChatFooter
                                onStartRecording={startRecording}
                                onToggleHint={() => setIsHintOpen(!isHintOpen)}
                                onToggleTask={() => setIsTaskOpen(!isTaskOpen)}
                            />
                        </div>
                    </Transition>

                    <div className="md:hidden">
                        <RecordingSheet
                            isOpen={isRecording}
                            onCancel={cancelRecording}
                            onSend={stopRecording}
                        />
                    </div>

                    <Transition
                        show={isRecording}
                        as={Fragment}
                        enter="transition-all duration-300 ease-out"
                        enterFrom="opacity-0 translate-y-4"
                        enterTo="opacity-100 translate-y-0"
                        leave="transition-all duration-200 ease-in"
                        leaveFrom="opacity-100 translate-y-0"
                        leaveTo="opacity-0 translate-y-4"
                    >
                        <div
                            className="md:hidden fixed bottom-0 left-0 right-0 z-30 
                          px-6 pb-[calc(22px+env(safe-area-inset-bottom))]"
                        >
                            <div className="relative flex items-center justify-center">
                                <button
                                    onClick={() => setIsHintOpen(!isHintOpen)}
                                    className="absolute left-0 p-2.5 rounded-full text-yellow-700 
                            bg-yellow-300/80 
                            shadow-lg"
                                >
                                    <LightBulbIcon className="w-5 h-5" />
                                </button>

                                <span className="px-4 py-2 text-sm font-semibold text-blue-700 bg-blue-100 rounded-full shadow-md">
                                    <span className="inline-block w-2 h-2 mr-2 bg-blue-500 rounded-full animate-pulse"></span>
                                    Listening...
                                </span>

                                <div className="absolute right-0 w-10"></div>
                            </div>
                        </div>
                    </Transition>
                </div>

                {/* KHUNG PHẢI - SIDEBAR */}
                <aside className="hidden relative md:flex md:flex-col md:w-96 lg:w-[28rem] md:bg-white md:rounded-2xl md:shadow-lg md:p-4 md:overflow-visible">
                    {/* Container cho cả 2 panel */}
                    <div className="flex flex-col h-full gap-4">
                        {/* Task Status Panel - 40% */}
                        <div className="flex-[0.4] min-h-0 overflow-y-auto">
                            <div className="p-4 border border-green-100 bg-gradient-to-br from-green-50 to-emerald-50 rounded-xl h-full">
                                <h4 className="mb-3 font-bold text-gray-900 flex items-center gap-2">
                                    <CheckCircleIcon className="w-5 h-5 text-green-600" />
                                    <span>Nhiệm vụ</span>
                                    <span className="ml-auto text-sm font-medium text-green-600 bg-green-100 px-2 py-0.5 rounded-full">
                                        {completedTasks.length}/{expectedTasks.length}
                                    </span>
                                </h4>
                                {expectedTasks.length > 0 ? (
                                    <ul className="space-y-2">
                                        {expectedTasks.map((task, index) => {
                                            const isCompleted = completedTasks.includes(task);
                                            return (
                                                <li key={index} className="flex items-start gap-2">
                                                    {isCompleted ? (
                                                        <CheckCircleIcon className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" />
                                                    ) : (
                                                        <div className="w-5 h-5 rounded-full border-2 border-gray-300 flex-shrink-0 mt-0.5" />
                                                    )}
                                                    <span className={`text-sm ${isCompleted ? "text-green-700 font-medium" : "text-gray-600"}`}>
                                                        {task}
                                                    </span>
                                                </li>
                                            );
                                        })}
                                    </ul>
                                ) : (
                                    <p className="text-sm italic text-gray-500">
                                        Không có nhiệm vụ nào cho scenario này.
                                    </p>
                                )}
                            </div>
                        </div>

                        {/* Suggestions Panel - 60% */}
                        <div className="flex-[0.6] min-h-0 flex flex-col">
                            {/* Nút Xem gợi ý - Đưa lên đầu */}
                            <button
                                onClick={() => setIsSidebarHintExpanded(!isSidebarHintExpanded)}
                                className="w-full flex items-center justify-center gap-2 px-3 py-2.5 mb-3
                                  rounded-xl font-semibold text-white text-sm
                                  bg-gradient-to-r from-pink-400 via-orange-400 to-yellow-400
                                  hover:from-pink-500 hover:via-orange-500 hover:to-yellow-500
                                  transition-all shadow-md hover:shadow-lg flex-shrink-0"
                            >
                                <LightBulbIcon className="w-4 h-4" />
                                <span>
                                    {isSidebarHintExpanded ? "Ẩn gợi ý" : "Xem gợi ý"}
                                </span>
                                {isSidebarHintExpanded ? (
                                    <ChevronUpIcon className="w-3.5 h-3.5" />
                                ) : (
                                    <ChevronDownIcon className="w-3.5 h-3.5" />
                                )}
                            </button>

                            <Transition
                                show={isSidebarHintExpanded}
                                enter="transition-all duration-300 ease-out"
                                enterFrom="opacity-0 max-h-0"
                                enterTo="opacity-100 max-h-[1000px]"
                                leave="transition-all duration-200 ease-in"
                                leaveFrom="opacity-100 max-h-[1000px]"
                                leaveTo="opacity-0 max-h-0"
                            >
                                <div className="overflow-hidden">
                                    <div className="p-4 border border-gray-100 bg-gray-50 rounded-xl max-h-[30vh] overflow-y-auto">
                                        <h4 className="mb-3 font-bold text-gray-900">
                                            Gợi ý trả lời
                                        </h4>
                                        {latestSuggestion ? (
                                            <div className="text-sm leading-relaxed text-gray-600">
                                                <ReactMarkdown
                                                    remarkPlugins={[remarkGfm]}
                                                    components={{
                                                        strong: ({ children }) => <span className="font-bold text-gray-900">{children}</span>,
                                                        p: ({ children }) => <p className="mb-3 last:mb-0">{children}</p>,
                                                        ul: ({ children }) => <ul className="pl-5 my-2 space-y-1 list-disc">{children}</ul>,
                                                        li: ({ children }) => <li className="text-gray-700">{children}</li>,
                                                    }}
                                                >
                                                    {latestSuggestion}
                                                </ReactMarkdown>
                                            </div>
                                        ) : (
                                            <p className="text-sm italic text-gray-500">
                                                Chưa có gợi ý nào cho bước này.
                                            </p>
                                        )}
                                    </div>
                                </div>
                            </Transition>
                        </div>
                    </div>

                    {/* NÚT MICRO - Căn giữa sidebar */}
                    <div
                        className="absolute z-30 left-1/2 -translate-x-1/2 bottom-[-40px] w-[88px] h-[88px]"
                    >
                        {/* Nút ghi âm Desktop - Hiển thị sau khi conversation đã bắt đầu */}
                        <Transition
                            show={conversationStarted && !isRecording && !isAiTyping}
                            as={Fragment}
                            enter="transition-opacity duration-200"
                            enterFrom="opacity-0"
                            enterTo="opacity-100"
                            leave="transition-opacity duration-100"
                            leaveFrom="opacity-100"
                            leaveTo="opacity-0"
                        >
                            <button
                                onClick={startRecording}
                                disabled={connectionState !== 'connected'}
                                className={`flex items-center justify-center w-full h-full text-white transition-transform rounded-full shadow-xl 
                                    ${connectionState === 'connected'
                                        ? 'bg-gradient-to-r from-pink-400 via-orange-400 to-yellow-400 hover:scale-105 cursor-pointer'
                                        : 'bg-gray-400 cursor-not-allowed'
                                    }`}
                            >
                                <MicrophoneIcon className="w-8 h-8" />
                            </button>
                        </Transition>
                    </div>
                </aside>

                {/* Recording UI Desktop - FIXED POSITION không gây layout shift */}
                <Transition
                    show={isRecording}
                    as={Fragment}
                    enter="transition-all duration-300 ease-out"
                    enterFrom="opacity-0 translate-y-4"
                    enterTo="opacity-100 translate-y-0"
                    leave="transition-all duration-200 ease-in"
                    leaveFrom="opacity-100 translate-y-0"
                    leaveTo="opacity-0 translate-y-4"
                >
                    <div
                        className="fixed z-20 hidden pointer-events-none md:block"
                        style={{
                            bottom: "0.5rem",
                            right: "0.5rem",
                            width: "24rem",
                        }}
                    >
                        <div className="pointer-events-auto">
                            <RecordingSheet
                                isOpen={isRecording}
                                onCancel={cancelRecording}
                                onSend={stopRecording}
                            />
                        </div>
                    </div>
                </Transition>

                <HintSheet
                    isOpen={isHintOpen}
                    onClose={() => setIsHintOpen(false)}
                    suggestion={latestSuggestion}
                />

                <TaskSheet
                    isOpen={isTaskOpen}
                    onClose={() => setIsTaskOpen(false)}
                    completedTasks={completedTasks}
                    expectedTasks={expectedTasks}
                />
            </div>

            {/* Session Resume Modal */}
            <SessionResumeModal
                isOpen={showResumeModal}
                onClose={() => setShowResumeModal(false)}
                onResume={handleResumeSession}
                onNewSession={handleNewSession}
                resumeInfo={resumeInfo}
                isLoading={isResumePending || isCreatePending}
            />
        </div>
    );
}
