import { useState, useRef, Fragment } from 'react';
import { useNavigate, useParams } from 'react-router-dom'; 
import { Transition } from '@headlessui/react';

import ChatHeader from '@/components/chat/ChatHeader';
import MessageList from '@/components/chat/MessageList';
import ChatFooter from '@/components/chat/ChatFooter';
import RecordingSheet from '@/components/chat/RecordingSheet';
import HintSheet from '@/components/chat/HintSheet';
import { LightBulbIcon, MicrophoneIcon, ChevronUpIcon, ChevronDownIcon } from '@heroicons/react/24/solid';

import { mockScenarios, Scenario } from '@/data/scenarios';


export interface Message {
  id: string;
  text: string;
  sender: 'ai' | 'user';
  status?: 'sent' | 'processing' | 'recording'; // 'processing' = đang chờ transcript từ BE
  audioBlob?: Blob; // Lưu audio để gửi cho BE (optional - nếu cần)
  isTranscript?: boolean; // Đánh dấu message này là transcript từ audio
}

const MOCK_INITIAL_MESSAGES: Message[] = [
  {
    id: '1',
    text: "Hello! I'm your interviewer for AI Engineer position at Paradox. Let's start with a simple question: Can you tell me a little about yourself?",
    sender: 'ai',
  },
];

const MOCK_AI_RESPONSES: string[] = [
  "Thank you for your answer! That's a great introduction. Now, can you tell me about your strengths and weaknesses?",
  "That's insightful. Finally, why are you interested in this position?",
  "Thank you for sharing that. This concludes our interview.",
];

const MOCK_TRANSCRIPTS: string[] = [
  "Hello, my name is Trung. I'm a computer science student at Danang University of Science and Technology. For example, I feel comfortable working with AI technologies because I've spent years studying machine learning.",
  
  "My strength is problem-solving and teamwork. For example, I feel comfortable taking ownership of complex tasks and breaking them down effectively. My weakness is that I sometimes spend too much time perfecting details.",
  
  "I'm interested in this position because I want to apply my AI knowledge to real-world problems. For example, creating solutions that have a positive social impact is something I feel comfortable dedicating my career to."
];


export default function ScenarioPage() {
  const navigate = useNavigate();
  
  const { id } = useParams();
  const currentScenario: Scenario | undefined = mockScenarios.find(s => s.id === id);

  const [messages, setMessages] = useState<Message[]>(MOCK_INITIAL_MESSAGES);
  const [aiResponseIndex, setAiResponseIndex] = useState(0); 
  const [isRecording, setIsRecording] = useState(false);
  const [isHintOpen, setIsHintOpen] = useState(false);
  const [isAiTyping, setIsAiTyping] = useState(false);
  
  const [isSidebarHintExpanded, setIsSidebarHintExpanded] = useState(false);
  
  const [recordingMessageId, setRecordingMessageId] = useState<string | null>(null);
  
  const wordIndexRef = useRef(0);
  const streamIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);


  const handleGoBack = () => {
    if (streamIntervalRef.current) {
      clearInterval(streamIntervalRef.current);
    }
    navigate('/'); 
  };
  
  const handleStartRecording = () => {
    if (isAiTyping) return; 
    setIsRecording(true);
    
    const recordingMsg: Message = {
      id: `recording-${Date.now()}`,
      text: '',
      sender: 'user',
      status: 'recording',
    };
    
    setRecordingMessageId(recordingMsg.id);
    setMessages((prev: Message[]) => [...prev, recordingMsg]);
  };
  
  const handleCancelRecording = () => {
    setIsRecording(false);
    
    if (recordingMessageId) {
      setMessages((prev: Message[]) => prev.filter(msg => msg.id !== recordingMessageId));
      setRecordingMessageId(null);
    }
  };
  
  const handleSendRecording = async () => {
  setIsRecording(false);
  
  if (recordingMessageId) {
    // Bước 1: Đổi status thành 'processing' (đang chờ transcript)
    setMessages((prev: Message[]) =>
      prev.map((msg: Message) =>
        msg.id === recordingMessageId 
          ? { ...msg, status: 'processing' }
          : msg
      )
    );

    // Lưu ID của message transcript để update đúng message này
    const currentTranscriptId = recordingMessageId;

    // Bước 2: Giả lập gọi API để lấy transcript (MOCK - 1.5s delay)
    setTimeout(() => {
      const mockTranscript = MOCK_TRANSCRIPTS[aiResponseIndex] || "This is a sample transcript from the audio recording.";
      
      // Bước 3: Cập nhật message với text rỗng, status = 'sent'
      setMessages((prev: Message[]) =>
        prev.map((msg: Message) =>
          msg.id === currentTranscriptId
            ? { 
                ...msg, 
                text: '', 
                status: 'sent',
                isTranscript: true
              }
            : msg
        )
      );

      setRecordingMessageId(null);

      // Bước 4: Streaming transcript text - DÙNG BIẾN ĐỂ TRACKING TEXT
      const transcriptWords = mockTranscript.split(' ');
      let transcriptWordIndex = 0;
      let currentTranscriptText = ''; 

      const transcriptInterval = setInterval(() => {
        if (transcriptWordIndex >= transcriptWords.length) {
          clearInterval(transcriptInterval);

          // Bước 5: Sau khi transcript streaming xong, AI bắt đầu phản hồi
          setTimeout(() => {
            const aiResponseText = MOCK_AI_RESPONSES[aiResponseIndex];
            if (!aiResponseText) return;

            const aiMessage: Message = {
              id: `ai-${Date.now()}`,
              text: '',
              sender: 'ai',
            };
            setMessages((prev: Message[]) => [...prev, aiMessage]);
            setIsAiTyping(true);

            const words = aiResponseText.split(' ');
            wordIndexRef.current = 0;

            streamIntervalRef.current = setInterval(() => {
              if (wordIndexRef.current < words.length) {
                setMessages((prevMessages: Message[]) => {
                  const oldLastMessage = prevMessages[prevMessages.length - 1];

                  const newLastMessage = {
                    ...oldLastMessage,
                    text: (oldLastMessage.text + ' ' + (words[wordIndexRef.current] || '')).trim()
                  };

                  return [...prevMessages.slice(0, -1), newLastMessage];
                });

                wordIndexRef.current++;
              } else {
                if (streamIntervalRef.current) {
                  clearInterval(streamIntervalRef.current);
                }
                setIsAiTyping(false);
                setAiResponseIndex((prev) => prev + 1);
              }
            }, 120);
          }, 500);
          
          return;
        }

        if (currentTranscriptText === '') {
          currentTranscriptText = transcriptWords[transcriptWordIndex];
        } else {
          currentTranscriptText = currentTranscriptText + ' ' + transcriptWords[transcriptWordIndex];
        }

        setMessages((prevMessages: Message[]) => {
          return prevMessages.map((msg) => {
            if (msg.id === currentTranscriptId) {
              return {
                ...msg,
                text: currentTranscriptText 
            }
          } return msg;  } );
        });

        transcriptWordIndex++;
      }, 100);
      
    }, 1500);
  }
};
  
  const handleToggleHint = () => {
    setIsHintOpen(!isHintOpen);
  };
  
  const handleToggleSidebarHint = () => {
    setIsSidebarHintExpanded(!isSidebarHintExpanded);
  };

  const handleViewFeedback = () => {
    navigate('/feedback');
  };

  // Kiểm tra xem trò chuyện đã kết thúc chưa
  const isConversationComplete = aiResponseIndex >= MOCK_AI_RESPONSES.length && !isAiTyping;

  if (!currentScenario) {
    return (
      <div className="flex flex-col w-full h-screen bg-white">
        <ChatHeader onGoBack={handleGoBack} title="Không tìm thấy kịch bản" />
        <div className="flex flex-col items-center justify-center flex-1 p-4 text-center">
          <h2 className="mb-2 text-xl font-bold text-gray-800">
            Không tìm thấy kịch bản
          </h2>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col w-full h-screen bg-white md:bg-gray-100">
      
      <ChatHeader onGoBack={handleGoBack} title={currentScenario.title} />
      
      {/* BODY - Thêm pb để tạo không gian cho nút micro */}
      <div className="flex flex-1 overflow-hidden md:p-2 md:gap-2 md:pb-14">
        
        {/* KHUNG TRÁI - CHAT */}
        <div className="flex flex-col flex-1 bg-white md:rounded-2xl md:shadow-lg md:overflow-hidden md:relative">
          
          <MessageList messages={messages} />
          
          {/* Footer Mobile - Nút xem kết quả khi trò chuyện kết thúc */}
          {isConversationComplete ? (
            <Transition
              show={isConversationComplete}
              as="footer"
              enter="transition-opacity duration-200"
              enterFrom="opacity-0"
              enterTo="opacity-100"
              leave="transition-opacity duration-100"
              leaveFrom="opacity-100"
              leaveTo="opacity-0"
            >
              <div className="p-4 bg-white border-t md:hidden">
                <button
                  onClick={handleViewFeedback}
                  className="flex items-center justify-center w-full gap-2 px-6 py-3 text-base font-semibold text-white transition-all shadow-lg rounded-xl bg-gradient-to-r from-pink-500 via-orange-500 to-yellow-500 hover:from-pink-600 hover:via-orange-600 hover:to-yellow-600 hover:shadow-xl"
                >
                  Xem kết quả phỏng vấn
                </button>
              </div>
            </Transition>
          ) : (
            <Transition
              show={!isRecording && !isAiTyping}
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
                  onStartRecording={handleStartRecording}
                  onToggleHint={handleToggleHint}
                />
              </div>
            </Transition>
          )}

          <div className="md:hidden">
            <RecordingSheet
              isOpen={isRecording}
              onCancel={handleCancelRecording}
              onSend={handleSendRecording}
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
            <div className="md:hidden fixed bottom-0 left-0 right-0 z-30 
                          px-6 pb-[calc(22px+env(safe-area-inset-bottom))]">
              
              <div className="relative flex items-center justify-center">
                
                <button
                  onClick={handleToggleHint}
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
        <aside className="hidden md:flex md:flex-col md:w-80 lg:w-96 md:bg-white md:rounded-2xl md:shadow-lg md:p-6 md:overflow-y-auto">
  
          {/* Bộ tiêu đề "Gợi ý" */}
          
          <Transition
            show={isSidebarHintExpanded}
            enter="transition-all duration-300 ease-out"
            enterFrom="opacity-0 max-h-0"
            enterTo="opacity-100 max-h-[600px]"
            leave="transition-all duration-200 ease-in"
            leaveFrom="opacity-100 max-h-[600px]"
            leaveTo="opacity-0 max-h-0"
          >
            <div className="mb-4 -mt-4 overflow-hidden">
              <div className="pt-2 space-y-4">
                <div className="p-4 border border-gray-100 bg-gray-50 rounded-xl">
                  <h4 className="mb-3 font-bold text-gray-900">Gợi ý trả lời</h4>
                  <p className="mb-3 text-sm leading-relaxed text-gray-700">
                    <span className="font-semibold">Sample answer:</span>
                  </p>
                  <p className="text-sm leading-relaxed text-gray-600">
                    "My name is [Your Name]. I'm currently a student at [University]. I'm interested in [Field] and I enjoy [Hobby]. I'm here today because I'm looking for opportunities to improve my English speaking skills."
                  </p>
                </div>
                
                <div className="p-4 border border-gray-100 bg-gray-50 rounded-xl">
                  <h4 className="mb-3 font-bold text-gray-900">Key vocabulary:</h4>
                  <div className="space-y-1 text-sm text-gray-600">
                    <p>• Introduce yourself</p>
                    <p>• Background</p>
                    <p>• Interests</p>
                    <p>• Goals</p>
                  </div>
                </div>
              </div>
            </div>
          </Transition>
          
          {/* Nút Xem gợi ý - Sát lên trên */}
          <button
            onClick={handleToggleSidebarHint}
            className="w-full flex items-center justify-center gap-2 px-3 py-2.5
                      rounded-xl font-semibold text-white text-sm
                      bg-gradient-to-r from-pink-400 via-orange-400 to-yellow-400
                      hover:from-pink-500 hover:via-orange-500 hover:to-yellow-500
                      transition-all shadow-md hover:shadow-lg"
          >
            <LightBulbIcon className="w-4 h-4" />
            <span>
              {isSidebarHintExpanded ? 'Ẩn gợi ý' : 'Xem gợi ý'}
            </span>
            {isSidebarHintExpanded ? (
              <ChevronUpIcon className="w-3.5 h-3.5" />
            ) : (
              <ChevronDownIcon className="w-3.5 h-3.5" />
            )}
          </button>

          {/* Nút Xem kết quả phỏng vấn - Hiển thị khi trò chuyện kết thúc */}
          <Transition
            show={isConversationComplete}
            enter="transition-all duration-300 ease-out"
            enterFrom="opacity-0 translate-y-4"
            enterTo="opacity-100 translate-y-0"
            leave="transition-all duration-200 ease-in"
            leaveFrom="opacity-100 translate-y-0"
            leaveTo="opacity-0 translate-y-4"
          >
            <button
              onClick={handleViewFeedback}
              className="flex items-center justify-center w-full gap-2 px-4 py-3 mt-4 text-base font-semibold text-white transition-all shadow-lg rounded-xl bg-gradient-to-r from-pink-500 via-orange-500 to-yellow-500 hover:from-pink-600 hover:via-orange-600 hover:to-yellow-600 hover:shadow-xl"
            >
              Xem kết quả phỏng vấn
            </button>
          </Transition>
        </aside>

      {/* PLACEHOLDER + NÚT MICRO - Giữ layout ổn định */}
      <div className="hidden md:block fixed z-30
                      md:right-[7.75rem] lg:right-[9.75rem]"
          style={{
            bottom: 'calc(0.5rem + 1rem)',
            width: '88px',
            height: '88px'
          }}>
        
        <Transition
          show={!isRecording && !isAiTyping && !isConversationComplete}
          as={Fragment}
          enter="transition-opacity duration-200"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="transition-opacity duration-100"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <button
            onClick={handleStartRecording}
            className="flex items-center justify-center w-full h-full text-white transition-transform rounded-full shadow-xl bg-gradient-to-r from-pink-400 via-orange-400 to-yellow-400 hover:scale-105"
          >
            <MicrophoneIcon className="w-8 h-8" />
          </button>
        </Transition>
      </div>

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
        <div className="fixed z-20 hidden pointer-events-none md:block"
            style={{
              bottom: '0.5rem',
              right: '0.5rem',
              width: '24rem'
            }}>
          <div className="pointer-events-auto">
            <RecordingSheet
              isOpen={isRecording}
              onCancel={handleCancelRecording}
              onSend={handleSendRecording}
            />
          </div>
        </div>
      </Transition>

      <HintSheet
        isOpen={isHintOpen}
        onClose={() => setIsHintOpen(false)}
      />
    </div>
    </div>
  );
}