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

// Tab đặc biệt — semantic rõ ràng, không cần mapping sang type_id
const TAB_DONE = 'Đã làm';
const TAB_NOT_DONE = 'Chưa làm';
const SPECIAL_TABS = [TAB_DONE, TAB_NOT_DONE];

type QueryMode = 'system' | 'byType' | 'done' | 'notdone';

function getQueryMode(activeCategory: string, selectedTypeId: number | null): QueryMode {
  if (activeCategory === TAB_DONE) return 'done';
  if (activeCategory === TAB_NOT_DONE) return 'notdone';
  if (selectedTypeId) return 'byType';
  return 'system';
}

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
    staleTime: 10 * 60 * 1000,
  });

  // Build categories: "Tất cả" + types từ API + 2 tab đặc biệt ở cuối
  const categories = useMemo(() => {
    if (!typesData?.data) return ['Tất cả', ...SPECIAL_TABS];
    return [
      'Tất cả',
      ...typesData.data.map((type: ScenarioType) => type.type_name),
      ...SPECIAL_TABS,
    ];
  }, [typesData]);

  // selectedTypeId chỉ áp dụng cho tab type thường (không phải tab đặc biệt)
  const selectedTypeId = useMemo(() => {
    if (SPECIAL_TABS.includes(activeCategory) || activeCategory === 'Tất cả' || !typesData?.data) return null;
    const type = typesData.data.find((t: ScenarioType) => t.type_name === activeCategory);
    return type?.id || null;
  }, [activeCategory, typesData]);

  const queryMode = getQueryMode(activeCategory, selectedTypeId);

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
    queryKey: ['scenarios', queryMode, selectedTypeId, debouncedSearch],
    queryFn: ({ pageParam = 1 }) => {
      const params = { page: pageParam, limit: 12, search: debouncedSearch || undefined };
      switch (queryMode) {
        case 'done':    return scenarioApi.getDone(params);
        case 'notdone': return scenarioApi.getNotDone(params);
        case 'byType':  return scenarioApi.getByType(selectedTypeId!, params);
        default:        return scenarioApi.getBySystem(params);
      }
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

  // Setup infinite scroll
  const handleLoadMore = useCallback(() => {
    if (hasNextPage && !isFetchingNextPage) fetchNextPage();
  }, [hasNextPage, isFetchingNextPage, fetchNextPage]);

  const sentinelRef = useInfiniteScroll({
    hasMore: !!hasNextPage,
    isLoading: isFetchingNextPage,
    onLoadMore: handleLoadMore,
  });

  if (isLoadingTypes) {
    return <LoadingScreen />;
  }

  const emptyTitle =
    activeCategory === TAB_DONE     ? 'Chưa có kịch bản nào được hoàn thành' :
    activeCategory === TAB_NOT_DONE ? 'Tuyệt vời! Bạn đã hoàn thành tất cả kịch bản' :
                                      'Chưa có tình huống nào';

  const emptyDesc =
    activeCategory === TAB_DONE     ? 'Hãy bắt đầu luyện tập một kịch bản để xem kết quả ở đây.' :
    activeCategory === TAB_NOT_DONE ? 'Tiếp tục giữ vững phong độ nhé!' :
                                      `Hiện tại chưa có kịch bản nào cho mục "${activeCategory}".`;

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
          specialTabs={SPECIAL_TABS}
        />
      </div>

      {isLoading ? (
        <div className="py-12">
          <LoadingScreen />
        </div>
      ) : scenarios.length > 0 ? (
        <>
          <div className="grid items-stretch w-full grid-cols-2 -mt-3 md:grid-cols-2 lg:grid-cols-3 gap-x-5 gap-y-7">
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
        </>
      ) : (
        <div className="flex flex-col items-center justify-center text-center p-10 
                        bg-white/50 rounded-lg shadow-md
                        border border-dashed border-gray-300
                        min-h-[300px] w-full -mt-3">
          <ArchiveBoxXMarkIcon className="w-16 h-16 mb-4 text-gray-400" />
          <h3 className="text-lg font-semibold text-gray-900">{emptyTitle}</h3>
          <p className="text-gray-600">{emptyDesc}</p>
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