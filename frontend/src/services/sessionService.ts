import axiosClient from "./AxiosClient";
import { generateMockSessions, TOTAL_MOCK_SESSIONS } from '@/utils/mockData';

// Set to true to use mock data for testing infinite scroll
const USE_MOCK_DATA = import.meta.env.VITE_USE_MOCK_DATA === 'true';

export interface ScenarioInfo {
  id: number;
  title: string;
  img_url: string | null;
  ai_role: string;
  user_role: string;
}

export interface Session {
  id: number;
  scenario_id: number;
  start_time: string;
  end_time: string | null;
  scenario: ScenarioInfo | null;
  overall_score: number | null;
}

export interface SessionResumeInfo {
  session_id: number;
  scenario_id: number;
  end_time: string;
  can_resume: boolean;
}

export interface ChatHistoryItem {
  role: 'ai' | 'user';
  content: string;
  audio_url: string | null;
}

export interface SessionInitResponse {
  status: 'resumed' | 'new' | 'prompt_resume';
  session_id: number | null;
  message: string;
  resume_info: SessionResumeInfo | null;
  history: ChatHistoryItem[] | null;
}

export interface PaginationParams {
  page?: number;
  limit?: number;
  date?: string; // YYYY-MM-DD format
}

export const sessionApi = {
  getAll: async (params?: PaginationParams) => {
    const requestParams: Record<string, any> = {
      page: params?.page || 1,
      limit: params?.limit || 12,
    };
    if (params?.date) {
      requestParams.date = params.date;
    }
    console.log('📡 Fetching sessions with params:', requestParams);

    // Mock data for testing
    if (USE_MOCK_DATA) {
      const { page, limit } = requestParams;

      // Simulate API delay
      await new Promise(resolve => setTimeout(resolve, 800));

      const data = generateMockSessions(page, limit);
      const total = TOTAL_MOCK_SESSIONS;

      // Only return data if within bounds
      if ((page - 1) * limit >= total) {
        console.log('📦 Mock sessions response: No more data');
        return {
          is_successful: true,
          data: [],
          message: 'No more data',
        };
      }

      console.log('📦 Mock sessions response:', {
        success: true,
        count: data.length,
        params: requestParams,
        note: 'MOCK DATA - Backend not called'
      });

      return {
        is_successful: true,
        data,
        message: 'Success (Mock)',
      };
    }

    const res = await axiosClient.get<ApiResponse<Session[]>>('/session', {
      params: requestParams,
    });

    console.log('📦 Sessions response:', {
      success: res.data.is_successful,
      count: Array.isArray(res.data.data) ? res.data.data.length : 0,
      params: requestParams
    });

    return res.data;
  },

  create: async (scenarioId: number) => {
    const payload = {
      start_time: new Date().toISOString(),
      end_time: new Date().toISOString(),
      scenario_id: scenarioId,
    };
    const res = await axiosClient.post<ApiResponse<Session>>('/session', payload);
    return res.data;
  },

  /**
   * Initialize session with resume flow
   * Returns: prompt_resume (has active session), new (created new), resumed
   */
  initSession: async (scenarioId: number): Promise<SessionInitResponse> => {
    const res = await axiosClient.post<SessionInitResponse>(
      `/session/init?scenario_id=${scenarioId}`
    );
    return res.data;
  },

  /**
   * Resume an existing session
   */
  resumeSession: async (sessionId: number): Promise<SessionInitResponse> => {
    const res = await axiosClient.post<SessionInitResponse>(
      `/session/resume/${sessionId}`
    );
    return res.data;
  },

  getFeedback: async (sessionId: number) => {
    const res = await axiosClient.get<ApiResponse<any>>(`/session/${sessionId}/feedback`);
    return res.data;
  },
};
