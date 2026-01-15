import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Tạo QueryClient instance với cấu hình mặc định
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false, // Không tự động refetch khi focus vào window
      retry: 1, // Retry 1 lần nếu request fail
      staleTime: 5 * 60 * 1000, // Data được coi là "fresh" trong 5 phút
    },
    mutations: {
      retry: 0, // Không retry mutations
    },
  },
});

interface QueryProviderProps {
  children: ReactNode;
}

/**
 * QueryProvider - Wrap app với TanStack Query
 */
export function QueryProvider({ children }: QueryProviderProps) {
  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
}

export { queryClient };

