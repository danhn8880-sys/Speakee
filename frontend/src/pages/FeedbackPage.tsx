import { useEffect, useState, useRef, useCallback } from 'react';
import { Helmet } from 'react-helmet-async';
import { useParams, useNavigate } from 'react-router-dom';
import logoImage from '@/assets/logo.png';
import { sessionApi } from '@/services/sessionService';

// Types based on API response
interface Message {
  content: string;
  audio_url: string;
}

interface WordPronunciation {
  word: string;
  index: number;
  is_error: boolean;
  ipa: string | null;
  audio_url: string | null;
}

interface PronunciationFeedback {
  score: number;
  status: string;
  message: string;
  words?: WordPronunciation[];
}

interface FluencyFeedback {
  score: number;
  total_silence_sec: number;
  pause_ratio: number;
  num_pauses: number;
}

interface GrammarError {
  error_sentence: string;
  correction: string;
  explanation: string[];
}

interface AccuracyFeedback {
  score: number;
  grammar_errors: GrammarError[];
  num_grammar_errors: number;
  word_error_rate: number;
}

interface DevelopmentFeedback {
  score: number;
  response_relevance: number;
  communication_maintenance: number;
  idea_development_quality: number;
  suggestions: string[];
}

interface VocabularyWord {
  word: string;
  level: string;
  context: string;
}

interface VocabularyFeedback {
  score: number;
  range_level: string;
  topic_breadth: string; // <BỎ RỒI Ạ>
  precision_level: string;
  vocabulary_used: VocabularyWord[];
  assessment: string;
}

interface Sentence {
  id: number;
  user_content: Message | null;
  ai_content: Message[] | null;
  pronunciation_feedback: PronunciationFeedback | null;
  fluency_feedback: FluencyFeedback | null;
  accuracy_feedback: AccuracyFeedback | null;
  development_feedback: DevelopmentFeedback | null;
  vocabulary_feedback: VocabularyFeedback | null;
}

interface FeedbackData {
  session_id: number;
  scenario_id: number;
  overall_score: number;
  fluency_score: number;
  pronunciation_score: number;
  accuracy_score: number;
  development_score: number;
  vocabulary_score: number;
  fluency_comment: string;
  pronunciation_comment: string;
  accuracy_comment: string;
  development_comment: string;
  vocabulary_comment: string;
  sentences: Sentence[];
  feedback_status: 'completed' | 'pending';
}

// Clickable audio bubble - click to play/stop, with progress bar
function AudioBubble({
  children,
  audioUrl,
  className
}: {
  children: React.ReactNode;
  audioUrl?: string;
  className?: string;
}) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [duration, setDuration] = useState(0);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const handleClick = () => {
    if (!audioUrl) return;

    if (!audioRef.current) {
      audioRef.current = new Audio(audioUrl);

      audioRef.current.onloadedmetadata = () => {
        if (audioRef.current) {
          setDuration(audioRef.current.duration);
        }
      };

      audioRef.current.onended = () => {
        setIsPlaying(false);
      };

      audioRef.current.onerror = () => {
        setIsPlaying(false);
      };
    }

    if (isPlaying) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      setIsPlaying(false);
    } else {
      audioRef.current.play().then(() => {
        setIsPlaying(true);
      }).catch((error) => {
        console.error('Audio play error:', error);
        setIsPlaying(false);
      });
    }
  };

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }
    };
  }, []);

  const canPlay = !!audioUrl;

  return (
    <div
      onClick={canPlay ? handleClick : undefined}
      className={`relative overflow-hidden ${className} ${canPlay ? 'cursor-pointer hover:opacity-90 transition-opacity' : ''}`}
    >
      {/* Progress bar */}
      <div
        className="absolute top-0 left-0 h-full bg-white/30"
        style={{
          width: isPlaying ? '100%' : '0%',
          transition: isPlaying
            ? `width ${duration}s linear`
            : 'width 0.15s ease-out',
        }}
      />
      <div className="relative z-10 flex items-center gap-2">
        {canPlay && <span className="text-xs opacity-70">{isPlaying ? '⏹' : '▶'}</span>}
        {children}
      </div>
    </div>
  );
}

// Interactive Transcript Component
function InteractiveTranscript({ words, fallbackText }: { words?: WordPronunciation[], fallbackText: string }) {
  const [playingWord, setPlayingWord] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const handleWordClick = (word: WordPronunciation, event: React.MouseEvent) => {
    event.stopPropagation(); // Prevent toggling the sentence accordion

    if (!word.audio_url) return;

    if (playingWord === word.word && audioRef.current) {
      audioRef.current.pause();
      setPlayingWord(null);
    } else {
      if (audioRef.current) {
        audioRef.current.pause();
      }
      const audio = new Audio(word.audio_url);
      audioRef.current = audio;
      setPlayingWord(word.word);
      audio.play().catch(console.error);
      audio.onended = () => setPlayingWord(null);
    }
  };

  if (!words || words.length === 0) {
    return <span>{fallbackText}</span>;
  }

  // Count how many errors we've already highlighted
  let highlightedErrorCount = 0;
  const MAX_DISPLAY_ERRORS = 5;

  return (
    <span className="leading-relaxed">
      {words.map((word, idx) => {
        const isPlaying = playingWord === word.word;

        // Only treat as error if it is an error AND we haven't reached the limit
        const shouldHighlightAsError = word.is_error && highlightedErrorCount < MAX_DISPLAY_ERRORS;
        if (shouldHighlightAsError) {
          highlightedErrorCount++;
        }

        if (shouldHighlightAsError) {
          // Error word: red underline, clickable, hoverable
          return (
            <span key={idx} className="group relative inline">
              <span
                className={`underline decoration-red-500 decoration-2 underline-offset-2 text-red-600 cursor-pointer transition-colors hover:text-red-700 hover:bg-red-50 px-0.5 rounded ${isPlaying ? 'bg-red-100' : ''}`}
                onClick={(e) => handleWordClick(word, e)}
              >
                {word.word}
              </span>

              {/* Tooltip on Hover */}
              <span className="absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 hidden group-hover:block z-50">
                <span className="bg-gray-900 text-white text-xs rounded-lg py-1.5 px-2.5 shadow-xl whitespace-nowrap">
                  <span className="font-bold text-yellow-400">/{word.ipa}/</span>
                  {word.audio_url && (
                    <span className="text-gray-400 ml-2 text-[10px]">click to listen</span>
                  )}
                  <span className="absolute top-full left-1/2 transform -translate-x-1/2 border-4 border-transparent border-t-gray-900"></span>
                </span>
              </span>
              {idx < words.length - 1 && ' '}
            </span>
          );
        } else {
          // Correct word: plain text with IPA tooltip (if available)
          return (
            <span key={idx} className="group relative inline">
              <span className="text-gray-800 hover:text-gray-600 cursor-default">
                {word.word}
              </span>

              {/* Tooltip on Hover - IPA only (if available) */}
              {word.ipa && (
                <span className="absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 hidden group-hover:block z-50">
                  <span className="bg-gray-900 text-white text-xs rounded-lg py-1.5 px-2.5 shadow-xl whitespace-nowrap">
                    <span className="text-green-400">/{word.ipa}/</span>
                    <span className="absolute top-full left-1/2 transform -translate-x-1/2 border-4 border-transparent border-t-gray-900"></span>
                  </span>
                </span>
              )}
              {idx < words.length - 1 && ' '}
            </span>
          );
        }
      })}
    </span>
  );
}

export default function FeedbackPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<FeedbackData | null>(null);
  const [animatedScores, setAnimatedScores] = useState({
    overall: 0,
    fluency: 0,
    pronunciation: 0,
    accuracy: 0,
    development: 0,
    vocabulary: 0,
  });
  const [expandedSentences, setExpandedSentences] = useState<Set<number>>(new Set());
  const [isPending, setIsPending] = useState(false);

  // Polling refs
  const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const pollCountRef = useRef(0);
  const MAX_POLL_ATTEMPTS = 12; // 12 x 5s = 60s max

  // Polling functions
  const stopPolling = useCallback(() => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
    pollCountRef.current = 0;
  }, []);

  const startPolling = useCallback((sessionId: number) => {
    if (pollingRef.current) return; // Already polling

    pollingRef.current = setInterval(async () => {
      pollCountRef.current++;

      if (pollCountRef.current >= MAX_POLL_ATTEMPTS) {
        stopPolling();
        return;
      }

      try {
        const res = await sessionApi.getFeedback(sessionId);
        if (res.is_successful && res.data?.feedback_status === 'completed') {
          setData(res.data);
          setIsPending(false);
          stopPolling();
          // Trigger animation
          setTimeout(() => {
            setAnimatedScores({
              overall: res.data.overall_score,
              fluency: res.data.fluency_score,
              pronunciation: res.data.pronunciation_score,
              accuracy: res.data.accuracy_score,
              development: res.data.development_score,
              vocabulary: res.data.vocabulary_score,
            });
          }, 100);
        }
      } catch (err) {
        console.error('Polling error:', err);
      }
    }, 5000); // Poll every 5 seconds
  }, [stopPolling]);

  // Cleanup on unmount
  useEffect(() => {
    return () => stopPolling();
  }, [stopPolling]);

  useEffect(() => {
    if (id) {
      fetchFeedback(Number(id));
    }
  }, [id]);

  const fetchFeedback = async (sessionId: number) => {
    try {
      setLoading(true);
      const response = await sessionApi.getFeedback(sessionId);
      if (response.is_successful && response.data) {
        setData(response.data);

        // Check if feedback is pending
        if (response.data.feedback_status === 'pending') {
          setIsPending(true);
          startPolling(sessionId);
        } else {
          setIsPending(false);
          stopPolling();
        }

        // Trigger animation
        setTimeout(() => {
          setAnimatedScores({
            overall: response.data.overall_score,
            fluency: response.data.fluency_score,
            pronunciation: response.data.pronunciation_score,
            accuracy: response.data.accuracy_score,
            development: response.data.development_score,
            vocabulary: response.data.vocabulary_score,
          });
        }, 100);
      } else {
        setError("Không thể tải kết quả feedback.");
      }
    } catch (err) {
      console.error(err);
      setError("Lỗi kết nối server.");
    } finally {
      setLoading(false);
    }
  };

  const toggleSentence = (id: number) => {
    setExpandedSentences(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const getScoreColor = (score: number) => {
    if (score >= 8) return 'text-green-500';
    if (score >= 6) return 'text-yellow-500';
    return 'text-red-500';
  };

  const getScoreBg = (score: number) => {
    if (score >= 8) return 'bg-green-500';
    if (score >= 6) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  const formatLabel = (text: string) => {
    // Convert snake_case to Title Case (e.g., "extremely_limited" -> "Extremely Limited")
    if (!text) return 'N/A';
    return text
      .split('_')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
      .join(' ');
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 border-4 border-orange-400 rounded-full animate-spin border-t-transparent"></div>
          <p className="font-medium text-gray-600">Đang tổng hợp kết quả...</p>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
        <div className="text-center">
          <p className="mb-4 text-red-600">{error || "Không có dữ liệu"}</p>
          <button onClick={() => navigate('/')} className="px-4 py-2 text-white bg-blue-500 rounded-lg hover:bg-blue-600">
            Về trang chủ
          </button>
        </div>
      </div>
    );
  }

  return (
    <>
      <Helmet>
        <title>SPEAKEE - Feedback Summary</title>
      </Helmet>

      <div className="min-h-screen px-4 py-8 bg-gradient-to-br from-slate-50 to-slate-100">
        <div className="max-w-4xl mx-auto">
          {/* Header */}
          <div className="flex items-center gap-3 mb-8">
            <img src={logoImage} alt="Logo" className="w-12 h-12 rounded-xl shadow-lg" />
            <div>
              <h1 className="text-2xl font-bold text-gray-800">Feedback Summary</h1>
              <p className="text-gray-500">Session #{data.session_id}</p>
            </div>
          </div>

          {/* Pending Notification */}
          {isPending && (
            <div className="mb-6 p-4 bg-amber-50 border border-amber-200 rounded-xl">
              <div className="flex items-center gap-3">
                <div className="w-6 h-6 border-2 border-amber-400 rounded-full animate-spin border-t-transparent" />
                <p className="text-amber-700">
                  Đang xử lý feedback... Tự động cập nhật khi hoàn thành.
                </p>
              </div>
            </div>
          )}

          {/* Score Section - 2 Column Layout */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            {/* Left: Overall Score */}
            <div className="md:col-span-1 p-6 bg-white shadow-xl rounded-2xl flex flex-col items-center justify-center">
              <div className="mb-2 text-sm font-medium text-gray-500 uppercase tracking-wide">Điểm tổng</div>
              <div className={`text-6xl font-bold ${getScoreColor(data.overall_score)}`}>
                {animatedScores.overall}
              </div>
              <div className="mt-2 text-gray-400">/ 10</div>
            </div>

            {/* Right: Score Cards Stacked */}
            <div className="md:col-span-2 space-y-4">
              {[
                // { label: 'Fluency', score: data.fluency_score, animated: animatedScores.fluency, comment: data.fluency_comment },
                { label: 'Pronunciation', score: data.pronunciation_score, animated: animatedScores.pronunciation, comment: data.pronunciation_comment },
                { label: 'Accuracy', score: data.accuracy_score, animated: animatedScores.accuracy, comment: data.accuracy_comment },
                { label: 'Development', score: data.development_score, animated: animatedScores.development, comment: data.development_comment },
                { label: 'Vocabulary', score: data.vocabulary_score, animated: animatedScores.vocabulary, comment: data.vocabulary_comment },
              ].map((item) => (
                <div key={item.label} className="p-4 bg-white shadow-lg rounded-xl">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-500">{item.label}</span>
                    <span className={`text-2xl font-bold ${getScoreColor(item.score)}`}>
                      {item.animated}
                    </span>
                  </div>
                  <div className="w-full h-2 mb-2 overflow-hidden bg-gray-200 rounded-full">
                    <div
                      className={`h-full rounded-full transition-all duration-1000 ${getScoreBg(item.score)}`}
                      style={{ width: `${item.animated * 10}%` }}
                    />
                  </div>
                  <div className="text-xs text-gray-500">{item.comment}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Sentences Detail */}
          <div className="mb-8">
            <h2 className="mb-4 text-xl font-bold text-gray-800">📝 Chi tiết từng câu hội thoại</h2>
            <div className="space-y-4">
              {data.sentences.map((sentence, idx) => (
                <div key={sentence.id} className="overflow-hidden bg-white shadow-lg rounded-xl">
                  {/* Sentence Header - Clickable */}
                  <button
                    onClick={() => toggleSentence(sentence.id)}
                    className="flex items-center justify-between w-full p-4 text-left hover:bg-gray-50 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <div className="flex items-center justify-center w-8 h-8 text-sm font-bold text-white rounded-full bg-gradient-to-r from-orange-400 to-pink-500">
                        {idx + 1}
                      </div>
                      <div className="flex-1">
                        <div className="font-medium text-gray-800 line-clamp-1">
                          {sentence.user_content?.content || "(Không có transcript)"}
                        </div>
                        <div className="flex gap-4 mt-1 text-xs text-gray-500 flex-wrap">
                          {sentence.pronunciation_feedback && (
                            <span className={getScoreColor(sentence.pronunciation_feedback.score)}>
                              Phát âm: {sentence.pronunciation_feedback.score}
                            </span>
                          )}
                          {sentence.accuracy_feedback && (
                            <span className={getScoreColor(sentence.accuracy_feedback.score)}>
                              Ngữ pháp: {sentence.accuracy_feedback.score}
                            </span>
                          )}
                          {/* {sentence.fluency_feedback && (
                            <span className={getScoreColor(sentence.fluency_feedback.score)}>
                              Trôi chảy: {sentence.fluency_feedback.score}
                            </span>
                          )} */}
                          {sentence.development_feedback && (
                            <span className={getScoreColor(sentence.development_feedback.score)}>
                              Phát triển: {sentence.development_feedback.score}
                            </span>
                          )}
                          {sentence.vocabulary_feedback && (
                            <span className={getScoreColor(sentence.vocabulary_feedback.score)}>
                              Từ vựng: {sentence.vocabulary_feedback.score}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <span className="text-gray-400">{expandedSentences.has(sentence.id) ? '▲' : '▼'}</span>
                  </button>

                  {/* Expanded Content */}
                  {expandedSentences.has(sentence.id) && (
                    <div className="px-4 pb-4 border-t border-gray-100">
                      {/* AI Content - Commented out
                      {sentence.ai_content && sentence.ai_content.length > 0 && (
                        <div className="pt-4 mb-4">
                          <div className="mb-2 text-sm font-semibold text-pink-600">🤖 AI nói:</div>
                          <div className="space-y-2">
                            {sentence.ai_content.map((msg, i) => (
                              <AudioBubble
                                key={i}
                                audioUrl={msg.audio_url}
                                className="p-3 rounded-lg bg-pink-50"
                              >
                                <span className="text-sm text-gray-700">{msg.content}</span>
                              </AudioBubble>
                            ))}
                          </div>
                        </div>
                      )}
                      */}

                      {/* User Content - Commented out
                      {sentence.user_content && (
                        <div className="mb-4">
                          <div className="mb-2 text-sm font-semibold text-blue-600">👤 Bạn nói:</div>
                          <AudioBubble
                            audioUrl={sentence.user_content.audio_url}
                            className="p-3 rounded-lg bg-blue-50"
                          >
                            <span className="text-sm text-gray-700">{sentence.user_content.content}</span>
                          </AudioBubble>
                        </div>
                      )}
                      */}

                      {/* Pronunciation Feedback with Interactive Transcript */}
                      {sentence.pronunciation_feedback && sentence.user_content?.content && (
                        <div className="mb-4">
                          <div className="mb-2 text-sm font-semibold text-orange-600">🎤 Phát âm:</div>
                          <div className="p-4 rounded-lg bg-orange-50">
                            <div className="text-sm text-gray-700">
                              {sentence.pronunciation_feedback.words && sentence.pronunciation_feedback.words.length > 0 ? (
                                <InteractiveTranscript
                                  words={sentence.pronunciation_feedback.words}
                                  fallbackText={sentence.user_content.content}
                                />
                              ) : (
                                <span>{sentence.user_content.content}</span>
                              )}
                            </div>
                          </div>
                        </div>
                      )}

                      {/* Grammar Errors */}
                      {sentence.accuracy_feedback && sentence.accuracy_feedback.grammar_errors.length > 0 && (
                        <div className="mb-4">
                          <div className="mb-2 text-sm font-semibold text-purple-600">📖 Lỗi ngữ pháp:</div>
                          <div className="space-y-3">
                            {sentence.accuracy_feedback.grammar_errors.map((err, i) => (
                              <div key={i} className="p-3 rounded-lg bg-purple-50">
                                <div className="mb-2">
                                  <span className="text-sm text-red-500 line-through">{err.error_sentence}</span>
                                </div>
                                <div className="mb-2">
                                  <span className="text-sm font-medium text-green-600">✓ {err.correction}</span>
                                </div>
                                <ul className="pl-4 space-y-1 text-xs text-gray-600 list-disc">
                                  {err.explanation.map((exp, j) => (
                                    <li key={j}>{exp}</li>
                                  ))}
                                </ul>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Fluency Info - Commented out
                      {sentence.fluency_feedback && (
                        <div className="mb-4">
                          <div className="mb-2 text-sm font-semibold text-teal-600">🗣️ Độ trôi chảy:</div>
                          <div className="p-3 rounded-lg bg-teal-50">
                            <div className="flex items-center justify-between mb-2">
                              <span className="text-sm font-medium text-teal-700">Điểm</span>
                              <span className={`text-lg font-bold ${getScoreColor(sentence.fluency_feedback.score)}`}>
                                {sentence.fluency_feedback.score}
                              </span>
                            </div>
                            <div className="w-full h-2 mb-3 overflow-hidden bg-teal-200 rounded-full">
                              <div
                                className={`h-full rounded-full ${getScoreBg(sentence.fluency_feedback.score)}`}
                                style={{ width: `${sentence.fluency_feedback.score * 10}%` }}
                              />
                            </div>
                            <div className="grid grid-cols-3 gap-2 text-xs text-gray-600">
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-teal-700">{sentence.fluency_feedback.num_pauses}</div>
                                <div>Số lần ngập ngừng</div>
                              </div>
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-teal-700">{sentence.fluency_feedback.total_silence_sec.toFixed(1)}s</div>
                                <div>Tổng im lặng</div>
                              </div>
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-teal-700">{(sentence.fluency_feedback.pause_ratio * 100).toFixed(0)}%</div>
                                <div>Tỉ lệ ngắt</div>
                              </div>
                            </div>
                          </div>
                        </div>
                      )}
                      */}

                      {/* Development Feedback */}
                      {sentence.development_feedback && (
                        <div className="mb-4">
                          <div className="mb-2 text-sm font-semibold text-indigo-600">💡 Phát triển ý:</div>
                          <div className="p-3 rounded-lg bg-indigo-50">
                            <div className="flex items-center justify-between mb-2">
                              <span className="text-sm font-medium text-indigo-700">Điểm tổng</span>
                              <span className={`text-lg font-bold ${getScoreColor(sentence.development_feedback.score)}`}>
                                {sentence.development_feedback.score}
                              </span>
                            </div>
                            <div className="w-full h-2 mb-3 overflow-hidden bg-indigo-200 rounded-full">
                              <div
                                className={`h-full rounded-full ${getScoreBg(sentence.development_feedback.score)}`}
                                style={{ width: `${sentence.development_feedback.score * 10}%` }}
                              />
                            </div>
                            <div className="grid grid-cols-3 gap-2 mb-3 text-xs text-gray-600">
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-indigo-700">{sentence.development_feedback.response_relevance}</div>
                                <div>Độ liên quan</div>
                              </div>
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-indigo-700">{sentence.development_feedback.communication_maintenance}</div>
                                <div>Duy trì giao tiếp</div>
                              </div>
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-indigo-700">{sentence.development_feedback.idea_development_quality}</div>
                                <div>Chất lượng ý tưởng</div>
                              </div>
                            </div>
                            {sentence.development_feedback.suggestions && sentence.development_feedback.suggestions.length > 0 && (
                              <div className="mt-3">
                                <div className="mb-2 text-xs font-semibold text-indigo-700">Gợi ý cải thiện:</div>
                                <ul className="pl-4 space-y-1 text-xs text-gray-600 list-disc">
                                  {sentence.development_feedback.suggestions.map((suggestion, i) => (
                                    <li key={i}>{suggestion}</li>
                                  ))}
                                </ul>
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Vocabulary Feedback */}
                      {sentence.vocabulary_feedback && (
                        <div className="mb-4">
                          <div className="mb-2 text-sm font-semibold text-amber-600">📚 Từ vựng:</div>
                          <div className="p-3 rounded-lg bg-amber-50">
                            <div className="flex items-center justify-between mb-2">
                              <span className="text-sm font-medium text-amber-700">Điểm</span>
                              <span className={`text-lg font-bold ${getScoreColor(sentence.vocabulary_feedback.score)}`}>
                                {sentence.vocabulary_feedback.score}
                              </span>
                            </div>
                            <div className="w-full h-2 mb-3 overflow-hidden bg-amber-200 rounded-full">
                              <div
                                className={`h-full rounded-full ${getScoreBg(sentence.vocabulary_feedback.score)}`}
                                style={{ width: `${sentence.vocabulary_feedback.score * 10}%` }}
                              />
                            </div>
                            <div className="grid grid-cols-3 gap-2 mb-3 text-xs">
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-amber-700">{formatLabel(sentence.vocabulary_feedback.range_level)}</div>
                                <div className="text-gray-600">Phạm vi</div>
                              </div>
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-amber-700">{formatLabel(sentence.vocabulary_feedback.topic_breadth)}</div>
                                <div className="text-gray-600">Độ rộng</div>
                              </div>
                              <div className="p-2 text-center bg-white rounded-lg">
                                <div className="font-semibold text-amber-700">{formatLabel(sentence.vocabulary_feedback.precision_level)}</div>
                                <div className="text-gray-600">Độ chính xác</div>
                              </div>
                            </div>
                            {sentence.vocabulary_feedback.vocabulary_used && sentence.vocabulary_feedback.vocabulary_used.length > 0 && (
                              <div className="mt-3">
                                <div className="mb-2 text-xs font-semibold text-amber-700">Từ vựng đã sử dụng:</div>
                                <div className="space-y-2">
                                  {sentence.vocabulary_feedback.vocabulary_used.map((vocab, i) => (
                                    <div key={i} className="p-2 bg-white rounded-lg">
                                      <div className="flex items-center gap-2 mb-1">
                                        <span className="px-2 py-0.5 text-xs font-bold text-amber-700 bg-amber-200 rounded">
                                          {vocab.word}
                                        </span>
                                        <span className="px-2 py-0.5 text-xs text-gray-600 bg-gray-100 rounded">
                                          {formatLabel(vocab.level)}
                                        </span>
                                      </div>
                                      <div className="text-xs italic text-gray-500">"{vocab.context}"</div>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}
                            {sentence.vocabulary_feedback.assessment && (
                              <div className="p-2 mt-3 text-xs text-gray-700 bg-white rounded-lg">
                                <div className="mb-1 font-semibold text-amber-700">Đánh giá:</div>
                                {sentence.vocabulary_feedback.assessment}
                              </div>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Encouragement */}
          <div className="p-6 mb-6 text-center bg-gradient-to-r from-green-50 to-emerald-50 rounded-2xl border-2 border-green-200">
            <p className="text-lg font-semibold text-green-700">
              Bạn đã làm tốt rồi! Tiếp tục luyện tập để cải thiện kỹ năng nói tiếng Anh của mình nhé! 💪
            </p>
          </div>

          {/* Actions */}
          <div className="flex justify-center gap-4">
            <button
              onClick={() => navigate('/')}
              className="px-6 py-3 font-semibold text-gray-600 bg-gray-100 rounded-xl hover:bg-gray-200 transition-colors"
            >
              Về trang chủ
            </button>
            <button
              onClick={() => navigate(`/scenario/${data.scenario_id}`)}
              className="px-6 py-3 font-semibold text-white bg-gradient-to-r from-orange-400 to-pink-500 rounded-xl hover:opacity-90 transition-opacity"
            >
              Thử lại
            </button>
          </div>
        </div>
      </div>
    </>
  );
}