import axiosClient from '@/services/AxiosClient';
import { Scenario } from '@/types/scenario';
import { generateMockScenarios, TOTAL_MOCK_ITEMS } from '@/utils/mockData';

// Set to true to use mock data for testing infinite scroll
const USE_MOCK_DATA = import.meta.env.VITE_USE_MOCK_DATA === 'true';

export interface PaginatedResponse<T> {
  data: T[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
    hasMore: boolean;
  };
}

export interface PaginationParams {
  page?: number;
  limit?: number;
  search?: string;
}

export interface ScenarioType {
  id: number;
  type_name: string;
}

export const scenarioApi = {
  // Get all scenarios for current user (system + user's own)
  getAll: async () => {
    const res = await axiosClient.get<ApiResponse<Scenario[]>>('/scenario/byall');
    return res.data;
  },

  // Get system-defined scenarios only
  getBySystem: async (params?: PaginationParams) => {
    // Mock data for testing
    if (USE_MOCK_DATA) {
      const page = params?.page || 1;
      const limit = params?.limit || 12;

      // Simulate API delay
      await new Promise(resolve => setTimeout(resolve, 500));

      const data = generateMockScenarios(page, limit);
      const total = TOTAL_MOCK_ITEMS;

      // Only return data if within bounds
      if ((page - 1) * limit >= total) {
        return {
          is_successful: true,
          data: [],
          message: 'No more data',
        };
      }

      return {
        is_successful: true,
        data,
        message: 'Success',
      };
    }

    const res = await axiosClient.get<ApiResponse<Scenario[]>>('/scenario/bysystem', {
      params: {
        offset: params?.page || 1,
        limit: params?.limit || 12,
        search: params?.search || undefined,
      },
    });
    return res.data;
  },

  // Get user's custom scenarios  
  getByUser: async (params?: PaginationParams) => {
    const res = await axiosClient.get<ApiResponse<Scenario[]>>('/scenario/byuser', {
      params: {
        page: params?.page || 1,
        limit: params?.limit || 12,
      },
    });
    return res.data;
  },

  // Get all scenario types
  getTypes: async () => {
    const res = await axiosClient.get<ApiResponse<ScenarioType[]>>('/scenario/types');
    return res.data;
  },

  // Get scenarios by type
  getByType: async (typeId: number, params?: PaginationParams) => {
    const res = await axiosClient.get<ApiResponse<Scenario[]>>(`/scenario/bytype/${typeId}`, {
      params: {
        offset: params?.page || 1,
        limit: params?.limit || 12,
        search: params?.search || undefined,
      },
    });
    return res.data;
  },

  // Get scenarios the user has practiced (Đã làm)
  getDone: async (params?: PaginationParams) => {
    const res = await axiosClient.get<ApiResponse<Scenario[]>>('/scenario/done', {
      params: {
        offset: params?.page || 1,
        limit: params?.limit || 12,
        search: params?.search || undefined,
      },
    });
    return res.data;
  },

  // Get system scenarios the user has NOT practiced (Chưa làm)
  getNotDone: async (params?: PaginationParams) => {
    const res = await axiosClient.get<ApiResponse<Scenario[]>>('/scenario/notdone', {
      params: {
        offset: params?.page || 1,
        limit: params?.limit || 12,
        search: params?.search || undefined,
      },
    });
    return res.data;
  },

  // Get single scenario by ID
  getById: async (id: number) => {
    const res = await axiosClient.get<ApiResponse<Scenario>>(`/scenario/${id}`);
    return res.data;
  },

  // Create new scenario with image upload
  create: async (formData: FormData) => {
    const res = await axiosClient.post<ApiResponse<Scenario>>('/scenario', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return res.data;
  },

  // Update scenario
  update: async (id: number, formData: FormData) => {
    const res = await axiosClient.put<ApiResponse<Scenario>>(`/scenario/${id}`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return res.data;
  },

  // Delete scenario
  delete: async (id: number) => {
    const res = await axiosClient.delete<ApiResponse<null>>(`/scenario/${id}`);
    return res.data;
  },
};

// Re-export Scenario type for convenience
export type { Scenario } from '@/types/scenario';
