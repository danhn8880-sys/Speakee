import { useMutation } from '@tanstack/react-query';
import { authApi, LoginResponse, RegisterRequest } from '@/services/authService';
import toast from 'react-hot-toast';
import { AxiosError } from 'axios';
import { setRefreshToken, setToken } from '@/utils/tokenStorage';
import { useAuth } from '@/contexts/AuthContext';

export function useRegister() {
  const { refetch } = useAuth();
  return useMutation<LoginResponse | undefined, AxiosError<ApiResponse<string>>, RegisterRequest>({
    mutationFn: authApi.register,
    onSuccess: (data) => {
      if (!data) return;
      // setToken(data!.access_token);
      // setRefreshToken(data!.refresh_token);
      refetch();
      toast.success("Đăng ký thành công! Vui lòng thêm thông tin để tiếp tục")
    },
    onError: (err) => {
      toast.error(err.response!.data.data);
    },
  });
}


