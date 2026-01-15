import React from 'react';

/**
 * Sentinel component to be placed at the end of scrollable content
 */
interface InfiniteScrollSentinelProps {
  sentinelRef: React.RefObject<HTMLDivElement>;
  isLoading: boolean;
  hasMore: boolean;
}

export function InfiniteScrollSentinel({
  sentinelRef,
  isLoading,
  hasMore,
}: InfiniteScrollSentinelProps) {
  return (
    <div ref={sentinelRef} className="py-4 text-center">
      {isLoading && hasMore && (
        <div className="flex items-center justify-center gap-2">
          <div className="w-6 h-6 border-3 border-gray-300 border-t-blue-500 rounded-full animate-spin"></div>
          <span className="text-sm text-gray-600">Đang tải thêm...</span>
        </div>
      )}
      {!hasMore && (
        <span className="text-sm text-gray-400">Đã hiển thị tất cả kết quả</span>
      )}
    </div>
  );
}
