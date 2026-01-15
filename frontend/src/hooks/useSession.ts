import { useMutation } from '@tanstack/react-query';

import { AxiosError } from 'axios';

import { Session, SessionInitResponse, sessionApi } from '@/services/sessionService';
import toast from 'react-hot-toast';

export function useCreateSession() {
  return useMutation<ApiResponse<Session>, AxiosError<ApiResponse<string>>, number>({
    mutationFn: sessionApi.create,
    onSuccess: (data) => {
      if (!data) return;
      toast.success("Session created successfully");
      return data.data;
    },
    onError: (err) => {
      toast.error(err.response!.data.data);
      throw err;
    },
  });
}

export function useInitSession() {
  return useMutation<SessionInitResponse, AxiosError<ApiResponse<string>>, number>({
    mutationFn: sessionApi.initSession,
    onError: (err) => {
      toast.error(err.response?.data?.data || 'Failed to initialize session');
      throw err;
    },
  });
}

export function useResumeSession() {
  return useMutation<SessionInitResponse, AxiosError<ApiResponse<string>>, number>({
    mutationFn: sessionApi.resumeSession,
    onSuccess: () => {
      toast.success("Session resumed successfully");
    },
    onError: (err) => {
      toast.error(err.response?.data?.data || 'Failed to resume session');
      throw err;
    },
  });
}
