import axiosClient from './AxiosClient';

export interface FeedbackData {
  session_id: number;
  user_transcript: string;
  ai_response: string;
  feedback_text?: string;
  rating?: number;
  metadata?: Record<string, unknown>;
}

export interface SaveChatData {
  session_id: number;
  user_transcript: string;
  ai_text: string;
  metadata?: {
    duration?: number;
    audio_quality?: string;
    [key: string]: unknown;
  };
}

export interface FeedbackResponse {
  id: number;
  session_id: number;
  created_at: string;
  updated_at: string;
}

export interface ChatResponse {
  id: number;
  session_id: number;
  user_message: string;
  ai_message: string;
  created_at: string;
}

export const feedbackApi = {
  /**
   * Save feedback from AI after processing user input
   */
  saveFeedback: async (data: FeedbackData): Promise<ApiResponse<FeedbackResponse>> => {
    try {
      const response = await axiosClient.post<ApiResponse<FeedbackResponse>>('/feedback', data);
      return response.data;
    } catch (error) {
      console.error('[FeedbackAPI] Error saving feedback:', error);
      throw error;
    }
  },

  /**
   * Save chat conversation (user transcript + AI response)
   */
  saveChat: async (data: SaveChatData): Promise<ApiResponse<ChatResponse>> => {
    try {
      const response = await axiosClient.post<ApiResponse<ChatResponse>>('/save_chat', data);
      return response.data;
    } catch (error) {
      console.error('[FeedbackAPI] Error saving chat:', error);
      throw error;
    }
  },

  /**
   * Get feedback history for a session
   */
  getFeedbackBySession: async (sessionId: number): Promise<ApiResponse<FeedbackResponse[]>> => {
    try {
      const response = await axiosClient.get<ApiResponse<FeedbackResponse[]>>(`/feedback/session/${sessionId}`);
      return response.data;
    } catch (error) {
      console.error('[FeedbackAPI] Error getting feedback:', error);
      throw error;
    }
  },

  /**
   * Get chat history for a session
   */
  getChatHistory: async (sessionId: number): Promise<ApiResponse<ChatResponse[]>> => {
    try {
      const response = await axiosClient.get<ApiResponse<ChatResponse[]>>(`/chat/session/${sessionId}`);
      return response.data;
    } catch (error) {
      console.error('[FeedbackAPI] Error getting chat history:', error);
      throw error;
    }
  },
};

