import axiosClient from '@/services/AxiosClient';
import { User } from '@/types/User';

export type CreateUser = Omit<User, 'id' | 'auth_id'>;

export const userApi = {
  createUser: async (payload: CreateUser) => {
    console.log('payload create user', payload);
    
    const res = await axiosClient.post<ApiResponse<User>>('/user', payload);
    return res.data;
  },
};


