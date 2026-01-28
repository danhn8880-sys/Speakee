import { createContext, useContext, useEffect, useMemo, useState, useCallback } from 'react';
import { authApi } from '@/services/authService';
import { useNavigate } from 'react-router-dom';
import { AxiosError } from 'axios';
import { User } from '@/types/User';
import LoadingScreen from '@/components/LoadingScreen';
import { removeToken } from '@/utils/tokenStorage';

type AuthUser = Omit<User, 'auth_id'> | null;

type AuthContextValue = {
  user: AuthUser;
  isLoading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
  setUser: (u: AuthUser) => void;
  isLoggedIn: boolean;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue>({
  user: null,
  isLoading: true,
  error: null,
  isLoggedIn: false,
  refetch: async () => { },
  setUser: () => { },
  logout: () => { },
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [isLoggedIn, setIsLoggedIn] = useState<boolean>(false);
  const [user, setUser] = useState<AuthUser>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const fetchMe = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await authApi.getMe();
      console.log('get_me', data);
      if (data.is_successful) {
        setUser(data.data);
        setIsLoggedIn(true);
      } else {
        setIsLoggedIn(false);
        setUser(null);
      }
    } catch (e: unknown) {
      const err = e as AxiosError<ApiResponse<string>>;
      console.error('error', err);
      const status = err.response?.data?.status_code;
      console.error('status', status);

      if (status === 420) {
        setIsLoggedIn(true);
        console.warn('navigate to user-info');
        navigate('/user-info');
        return
      }

      if (status === 401 || status === 403) {
        setUser(null);
        setIsLoggedIn(false);
        navigate('/auth');
        return;
      }

      setIsLoggedIn(false);
      setError(err.message ?? 'Failed to fetch user');
    } finally {
      setIsLoading(false);
    }
  };
  console.log('user', user);

  useEffect(() => {
    fetchMe();
  }, []);

  // Logout function
  const logout = useCallback(() => {
    removeToken();
    setUser(null);
    setIsLoggedIn(false);
    navigate('/auth');
  }, [navigate]);

  const value = useMemo<AuthContextValue>(() => ({
    user,
    isLoading,
    isLoggedIn,
    error,
    refetch: fetchMe,
    setUser,
    logout,
  }), [user, isLoading, error, isLoggedIn, logout]);

  return (
    <AuthContext.Provider value={value}>
      {isLoading ? <LoadingScreen /> : children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}


