import axiosClient from '@/services/AxiosClient';
import { setToken, setRefreshToken } from '@/utils/tokenStorage';
import { User } from '@/types/User';

/**
 * Types cho Login API
 */
export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
}



/**
 * API Service cho Authentication
 */
export const authApi = {

  login: async (credentials: LoginRequest) => {
    const response = await axiosClient.post<ApiResponse<LoginResponse>>('/auth/login', credentials);
    const data = response.data;
    // if (data.is_successful) {
    //   setToken(data.data.access_token);
    //   setRefreshToken(data.data.refresh_token);
    // }
    return data.data;
  },

  register: async (payload: RegisterRequest) => {
    const response = await axiosClient.post<ApiResponse<LoginResponse>>('/auth/register', payload);
    return response.data.data;
  },

  getMe: async () => {
    const response = await axiosClient.get<ApiResponse<Omit<User,'auth_id'>>>('/user/get_me');
    return response.data;
  },

  googleLogin: async (credential: string) => {
    const response = await axiosClient.post<ApiResponse<LoginResponse>>('/auth/google/login', { credential });
    return response.data.data;
  },
};

