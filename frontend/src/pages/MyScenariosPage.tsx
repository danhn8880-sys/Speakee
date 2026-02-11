import { useState, useMemo, useCallback, useEffect } from 'react';

// Set page title
const usePageTitle = () => {
  useEffect(() => {
    document.title = 'Kịch bản của tôi - Speakee';
    return () => { document.title = 'Speakee'; };
  }, []);
};
import { ArchiveBoxXMarkIcon } from '@heroicons/react/24/outline';
import { useInfiniteQuery } from '@tanstack/react-query';
import { scenarioApi } from '@/services/scenarioService';
import { Scenario } from '@/types/scenario';
import ScenarioCard from '@/components/ScenarioCard';
import ScenarioModal from '@/components/ScenarioModal';
import LoadingScreen from '@/components/LoadingScreen';
import CustomScenarioPage from '../components/CustomScenarioModel';
import { useInfiniteScroll } from '@/hooks/useInfiniteScroll';
import { InfiniteScrollSentinel } from '@/components/InfiniteScrollSentinel';

export default function MyScenariosPage() {
  usePageTitle();
  const [viewingScenario, setViewingScenario] = useState<Scenario | null>(null);

  // Fetch user's scenarios with infinite query
  const {
    data,
    isLoading,
    error,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
  } = useInfiniteQuery({
    queryKey: ['scenarios', 'byUser'],
    queryFn: ({ pageParam = 1 }) => scenarioApi.getByUser({ page: pageParam, limit: 12 }),
    getNextPageParam: (lastPage, allPages) => {
      const hasMore = Array.isArray(lastPage.data) && lastPage.data.length === 12;
      return hasMore ? allPages.length + 1 : undefined;
    },
    initialPageParam: 1,
    staleTime: 5 * 60 * 1000,
  });

  // Flatten all pages into single array
  const scenarios: Scenario[] = useMemo(() => {
    if (!data?.pages) return [];
    return data.pages.flatMap(page => 
      page?.is_successful && Array.isArray(page.data) ? page.data : []
    );
  }, [data]);

  // Setup infinite scroll
  const handleLoadMore = useCallback(() => {
    if (hasNextPage && !isFetchingNextPage) {
      fetchNextPage();
    }
  }, [hasNextPage, isFetchingNextPage, fetchNextPage]);

  const sentinelRef = useInfiniteScroll({
    hasMore: !!hasNextPage,
    isLoading: isFetchingNextPage,
    onLoadMore: handleLoadMore,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full pt-20">
        <LoadingScreen />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center w-full h-full pt-10">
        <div className="flex flex-col items-center justify-center w-full max-w-md p-8 text-center border border-red-200 shadow-lg bg-red-50 rounded-2xl">
          <h3 className="mb-2 text-lg font-bold text-red-800">
            Có lỗi xảy ra
          </h3>
          <p className="text-sm text-red-600">
            Không thể tải danh sách kịch bản. Vui lòng thử lại sau.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col w-full h-full pt-4">
      {
        scenarios.length > 0 ? (
        <>
          {/* Header with create button */}
          <div className="flex items-center justify-between mb-6 px-2">
            <h2 className="text-xl font-bold text-gray-900">
              Kịch bản của tôi ({scenarios.length})
            </h2>
            <CustomScenarioPage />
          </div>

          {/* Scenario grid */}
          <div className="grid items-stretch w-full grid-cols-2 md:grid-cols-2 lg:grid-cols-3 gap-x-5 gap-y-7">
            {scenarios.map((scenario) => (
              <ScenarioCard 
                key={scenario.id} 
                scenario={scenario}
                onViewDetails={() => setViewingScenario(scenario)} 
              />
            ))}
          </div>

          <InfiniteScrollSentinel
            sentinelRef={sentinelRef}
            isLoading={isFetchingNextPage}
            hasMore={!!hasNextPage}
          />

          {/* Scenario Modal */}
          {viewingScenario && (
            <ScenarioModal 
              scenario={viewingScenario} 
              onClose={() => setViewingScenario(null)} 
            />
          )}
        </>
      ) 
      : 
      (
        /* Empty state */
        <div className="flex flex-col items-center justify-center w-full h-full pt-10 md:justify-start">
          <div 
            className="flex flex-col items-center justify-center w-full max-w-md p-8 text-center border border-gray-200 shadow-lg md:p-10 bg-white/80 rounded-2xl"
          >
            <div className="flex items-center justify-center w-20 h-20 mb-5 bg-gray-100 rounded-full">
              <ArchiveBoxXMarkIcon className="w-10 h-10 text-gray-400" />
            </div>
            
            <h3 className="mb-2 text-lg font-bold text-gray-900">
              Chưa có kịch bản nào
            </h3>
            <p className="max-w-xs px-4 text-sm text-gray-600">
              Bạn chưa tạo kịch bản nào. Hãy nhấn nút "Tạo kịch bản" để bắt đầu.
            </p>

            <div className="mt-4">
              <CustomScenarioPage />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}