import { Fragment } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { Clock, PlayCircle, PlusCircle } from 'lucide-react';
import { SessionResumeInfo } from '@/services/sessionService';

interface SessionResumeModalProps {
  isOpen: boolean;
  onClose: () => void;
  onResume: () => void;
  onNewSession: () => void;
  resumeInfo: SessionResumeInfo | null;
  isLoading?: boolean;
}

export default function SessionResumeModal({
  isOpen,
  onClose,
  onResume,
  onNewSession,
  resumeInfo,
  isLoading = false,
}: SessionResumeModalProps) {
  const formatTime = (dateStr: string) => {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);

    if (diffMins < 1) {
      return 'vừa xong';
    } else if (diffMins < 60) {
      return `${diffMins} phút trước`;
    } else {
      return date.toLocaleTimeString('vi-VN', {
        hour: '2-digit',
        minute: '2-digit'
      });
    }
  };

  return (
    <Transition appear show={isOpen} as={Fragment}>
      <Dialog as="div" className="relative z-50" onClose={onClose}>
        <Transition.Child
          as={Fragment}
          enter="ease-out duration-300"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="ease-in duration-200"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" />
        </Transition.Child>

        <div className="fixed inset-0 overflow-y-auto">
          <div className="flex min-h-full items-center justify-center p-4 text-center">
            <Transition.Child
              as={Fragment}
              enter="ease-out duration-300"
              enterFrom="opacity-0 scale-95"
              enterTo="opacity-100 scale-100"
              leave="ease-in duration-200"
              leaveFrom="opacity-100 scale-100"
              leaveTo="opacity-0 scale-95"
            >
              <Dialog.Panel className="w-full max-w-md transform overflow-hidden rounded-2xl bg-gradient-to-br from-slate-800 to-slate-900 p-6 text-left align-middle shadow-xl transition-all border border-slate-700">
                <Dialog.Title
                  as="h3"
                  className="text-lg font-semibold leading-6 text-white flex items-center gap-2"
                >
                  <Clock className="w-5 h-5 text-blue-400" />
                  Tiếp tục phiên trước?
                </Dialog.Title>

                <div className="mt-4">
                  <p className="text-sm text-slate-300">
                    Bạn có một phiên học chưa hoàn thành. Bạn muốn tiếp tục hay bắt đầu phiên mới?
                  </p>

                  {resumeInfo && (
                    <div className="mt-3 p-3 bg-slate-700/50 rounded-lg border border-slate-600">
                      <div className="flex items-center gap-2 text-sm text-slate-400">
                        <Clock className="w-4 h-4" />
                        <span>
                          Hoạt động lần cuối: {formatTime(resumeInfo.end_time)}
                        </span>
                      </div>
                    </div>
                  )}
                </div>

                <div className="mt-6 flex gap-3">
                  <button
                    type="button"
                    disabled={isLoading}
                    className="flex-1 inline-flex justify-center items-center gap-2 rounded-lg border border-slate-600 bg-slate-700 px-4 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 transition-colors disabled:opacity-50"
                    onClick={onNewSession}
                  >
                    <PlusCircle className="w-4 h-4" />
                    Phiên mới
                  </button>
                  <button
                    type="button"
                    disabled={isLoading}
                    className="flex-1 inline-flex justify-center items-center gap-2 rounded-lg bg-gradient-to-r from-blue-600 to-purple-600 px-4 py-2.5 text-sm font-medium text-white hover:from-blue-500 hover:to-purple-500 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 transition-all disabled:opacity-50"
                    onClick={onResume}
                  >
                    <PlayCircle className="w-4 h-4" />
                    {isLoading ? 'Đang tải...' : 'Tiếp tục'}
                  </button>
                </div>
              </Dialog.Panel>
            </Transition.Child>
          </div>
        </div>
      </Dialog>
    </Transition>
  );
}
