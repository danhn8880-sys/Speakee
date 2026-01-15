export default function LoadingScreen() {
  return (
    <div className="flex items-center justify-center w-full min-h-screen bg-gray-50">
      <div className="flex flex-col items-center gap-4">
        <div className="w-10 h-10 border-4 border-gray-200 rounded-full border-t-primary-500 animate-spin" />
        <p className="text-sm text-gray-600">Đang tải dữ liệu...</p>
      </div>
    </div>
  );
}


