import { useMutation } from '@tanstack/react-query';
import { authApi, LoginRequest, LoginResponse } from '@/services/authService';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { AxiosError } from 'axios';
import { useAuth } from '../contexts/AuthContext';


export function useLogin() {
  const navigate = useNavigate();
  const { refetch } = useAuth()
  return useMutation<LoginResponse, AxiosError<ApiResponse<string>>, LoginRequest>({
    mutationFn: authApi.login,
    onSuccess: (_) => {
      toast.success('Đăng nhập thành công!');
      refetch();
    },
    onError: (error) => {
      toast.error(error.response!.data.data);
      console.error('error', error.response?.data);
    },
  });
}

export function useRegister() {}
