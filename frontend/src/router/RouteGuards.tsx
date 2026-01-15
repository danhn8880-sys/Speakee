import { Navigate } from 'react-router-dom';
import { PropsWithChildren } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import LoadingScreen from '@/components/LoadingScreen';
import { getToken } from '@/utils/tokenStorage';

export function RequireAuth({ children }: PropsWithChildren) {
  const { user, isLoading, isLoggedIn } = useAuth();
  if (isLoading) return <LoadingScreen />;
  if (!user && !isLoggedIn) {
    console.log('user not found, navigate to auth');
    return <Navigate to="/auth" replace />;
  }
  if (!user && isLoggedIn) {
    console.log('user not found, but logged in, redirect user-info');
    return <Navigate to="/user-info" replace />;
  }

  return <>{children}</>;
}

export function BlockAuthedFor({ children }: PropsWithChildren) {
  const { user, isLoading } = useAuth();
  if (isLoading) return <LoadingScreen />;
  if (user) {
    console.log('user found, navigate to home');
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
}

export function RequireTokenNoUser({ children }: PropsWithChildren) {
  const { user, isLoading, isLoggedIn } = useAuth();
  console.log('isLoggedIn', isLoggedIn);
  if (isLoading) return <LoadingScreen />;

  if (user){
    console.log('user found, navigate to home');
    return <Navigate to="/" replace />;
  }

  if (!isLoggedIn){
    console.log('not logged in, navigate to auth');
    return <Navigate to="/auth" replace />;
  }

  return <>{children}</>;
}


