import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig, AxiosResponse } from 'axios';
import { removeToken } from '@/utils/tokenStorage';

const isProd =
typeof import.meta.env.VITE_PRODUCTION === 'string'
  ? import.meta.env.VITE_PRODUCTION.toLowerCase() === 'true'
  : import.meta.env.PROD;

const BASE_URL =
isProd
  ? (import.meta.env.VITE_BASE_URL_PRODUCTION || import.meta.env.VITE_BASE_URL)
  : (import.meta.env.VITE_BASE_URL_DEV || import.meta.env.VITE_BASE_URL);

// Tạo axios instance với cấu hình mặc định
const axiosClient: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 10000, // 10 giây
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
});

axiosClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    return config;
  },
  (error: AxiosError) => {
    // Xử lý lỗi khi gửi request
    return Promise.reject(error);
  }
);

/**
 * Response Interceptor: Xử lý lỗi authentication
 */
axiosClient.interceptors.response.use(
  (response: AxiosResponse<any>) => {
    return response;
  },
  (error: AxiosError) => {
    // Xử lý lỗi từ server
    if (error.response) {
      const status = error.response.status;
      
      // Nếu token không hợp lệ hoặc hết hạn (401 Unauthorized)
      if (status === 401) {
        // Xóa token cũ
        removeToken();
        
        // Redirect về trang login (nếu không phải đang ở trang login)
        if (window.location.pathname !== '/login' && window.location.pathname !== '/auth') {
          // Có thể dispatch event hoặc redirect
          window.location.href = '/auth';
        }
      }
      
      // Có thể xử lý thêm các lỗi khác ở đây
      // Ví dụ: 403 Forbidden, 500 Server Error, etc.
    } else if (error.request) {
      // Request đã được gửi nhưng không nhận được response
      console.error('Không nhận được response từ server:', error.request);
    } else {
      // Lỗi khi setup request
      console.error('Lỗi khi setup request:', error.message);
    }
    
    return Promise.reject(error );
  }
);

export default axiosClient;

