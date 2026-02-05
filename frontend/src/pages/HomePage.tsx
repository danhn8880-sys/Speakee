import { useState, useMemo, useCallback, useEffect } from 'react';
import FilterChips from '../components/FilterChips';
import ScenarioCard from '../components/ScenarioCard';

// Set page title
const usePageTitle = () => {
  useEffect(() => {
    document.title = 'Trang chủ - Speakee';
    return () => { document.title = 'Speakee'; };
  }, []);
};
import { ArchiveBoxXMarkIcon } from '@heroicons/react/24/outline';
import ScenarioModal from '@/components/ScenarioModal';
import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { scenarioApi, ScenarioType } from '@/services/scenarioService';
import { Scenario } from '@/types/scenario';
import LoadingScreen from '@/components/LoadingScreen';
import { useInfiniteScroll } from '@/hooks/useInfiniteScroll';
import { InfiniteScrollSentinel } from '@/components/InfiniteScrollSentinel';

export default function HomePage() {
  usePageTitle();
  const [activeCategory, setActiveCategory] = useState<string>('Tất cả');
  const [viewingScenario, setViewingScenario] = useState<Scenario | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [debouncedSearch, setDebouncedSearch] = useState<string>('');

  // Fetch scenario types
  const { data: typesData, isLoading: isLoadingTypes } = useQuery({
    queryKey: ['scenarioTypes'],
    queryFn: scenarioApi.getTypes,
    staleTime: 10 * 60 * 1000, // Cache for 10 minutes
  });

  // Build categories from API data
  const categories = useMemo(() => {
    if (!typesData?.data) return ['Tất cả'];
    return ['Tất cả', ...typesData.data.map((type: ScenarioType) => type.type_name)];
  }, [typesData]);

  // Get selected type ID
  const selectedTypeId = useMemo(() => {
    if (activeCategory === 'Tất cả' || !typesData?.data) return null;
    const type = typesData.data.find((t: ScenarioType) => t.type_name === activeCategory);
    return type?.id || null;
  }, [activeCategory, typesData]);

  // Debounce search query
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(searchQuery);
    }, 500);

    return () => clearTimeout(timer);
  }, [searchQuery]);

  const {
    data,
    isLoading,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
  } = useInfiniteQuery({
    queryKey: ['scenarios', selectedTypeId ? 'byType' : 'bySystem', selectedTypeId, debouncedSearch],
    queryFn: ({ pageParam = 1 }) => {
      // If a specific type is selected, fetch by type (with search support if API supports it)
      if (selectedTypeId) {
        return scenarioApi.getByType(selectedTypeId, {
          page: pageParam,
          limit: 12,
          search: debouncedSearch || undefined
        });
      }
      // Otherwise fetch all system scenarios with search
      return scenarioApi.getBySystem({
        page: pageParam,
        limit: 12,
        search: debouncedSearch || undefined
      });
    },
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

  // For now, show all scenarios (category filter can be added later)
  const filteredScenarios = scenarios;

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

  // Show loading state for types
  if (isLoadingTypes) {
    return <LoadingScreen />;
  }

  return (
    <div className="relative w-full">
      {/* Search Bar */}
      <div className="mb-4 -mt-2">
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Tìm kiếm kịch bản..."
          className="w-full px-4 py-2.5 text-sm border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-pink-500 focus:border-transparent transition-all"
        />
      </div>

      <div className="-mt-2">
        <FilterChips
          categories={categories}
          activeCategory={activeCategory}
          onSelectCategory={setActiveCategory}
          isModalOpen={!!viewingScenario}
        />
      </div>

      {isLoading ? (
        <div className="py-12">
          <LoadingScreen />
        </div>
      ) : filteredScenarios.length > 0 ? (
        <>
          <div className="grid items-stretch w-full grid-cols-2 -mt-3 md:grid-cols-2 lg:grid-cols-3 gap-x-5 gap-y-7">
            {filteredScenarios.map((scenario) => (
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
        </>
      ) : (
        <div className="flex flex-col items-center justify-center text-center p-10 
                        bg-white/50 rounded-lg shadow-md
                        border border-dashed border-gray-300
                        min-h-[300px] w-full -mt-3">

          <ArchiveBoxXMarkIcon className="w-16 h-16 mb-4 text-gray-400" />

          <h3 className="text-lg font-semibold text-gray-900">
            Chưa có tình huống nào
          </h3>
          <p className="text-gray-600">
            Hiện tại chưa có kịch bản nào cho mục "{activeCategory}".
          </p>
        </div>
      )}

      {viewingScenario && (
        <ScenarioModal
          scenario={viewingScenario}
          onClose={() => setViewingScenario(null)}
        />
      )}
    </div>
  );
}