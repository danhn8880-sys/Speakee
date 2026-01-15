import { Fragment } from 'react';
import { Transition } from '@headlessui/react';
import { XMarkIcon } from '@heroicons/react/24/solid';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface HintSheetProps {
  isOpen: boolean;
  onClose: () => void;
  suggestion?: string;
}

export default function HintSheet({ isOpen, onClose, suggestion }: HintSheetProps) {
  return (
    <>
      <Transition
        show={isOpen}
        as={Fragment}
        enter="transition-opacity duration-200"
        enterFrom="opacity-0"
        enterTo="opacity-100"
        leave="transition-opacity duration-200"
        leaveFrom="opacity-100"
        leaveTo="opacity-0"
      >
        {/* Lớp nền mờ */}
        <div className="fixed inset-0 z-40 bg-black/30" />
      </Transition>

      <Transition
        show={isOpen}
        as={Fragment}
        enter="transition-all duration-300 ease-out"
        enterFrom="opacity-0 translate-y-4 md:translate-y-0 md:scale-95"
        enterTo="opacity-100 translate-y-0 md:scale-100"
        leave="transition-all duration-200 ease-in"
        leaveFrom="opacity-100 translate-y-0 md:scale-100"
        leaveTo="opacity-0 translate-y-4 md:translate-y-0 md:scale-95"
      >
        <div className="fixed bottom-6 left-4 right-4 z-50
                        md:inset-0 md:flex md:items-center md:justify-center md:p-4">

          {/* Container trắng */}
          <div className="relative bg-white
                          rounded-2xl shadow-[0_8px_24px_rgba(0,0,0,0.15)]
                          px-5 pb-6 pt-3 
                          max-w-md mx-auto
                          md:p-6 md:max-w-sm">

            {/* NÚT X - Góc phải trên */}
            <button
              onClick={onClose}
              className="absolute top-2 right-3 md:top-4 md:right-4 p-2 text-gray-400 hover:text-gray-600 transition-colors rounded-full hover:bg-gray-100 z-10"
            >
              <XMarkIcon className="w-6 h-6" />
            </button>

            {/* Tiêu đề - Ở vùng trắng */}
            <h4 className="font-bold text-gray-900 mb-4 text-lg md:text-base pr-12">
              Gợi ý trả lời
            </h4>

            {/* Nội dung */}
            <div className="space-y-4">

              {/* KHUNG XÁM 1 - Gợi ý chính */}
              <div className="bg-gray-50 rounded-xl px-4 py-4 border border-gray-100 max-h-[60vh] overflow-y-auto">


                {suggestion ? (
                  <div className="text-base md:text-sm text-gray-600 leading-relaxed pr-10 md:pr-0">
                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={{
                        strong: ({ children }) => <span className="font-bold text-gray-900">{children}</span>,
                        p: ({ children }) => <p className="mb-3 last:mb-0">{children}</p>,
                        ul: ({ children }) => <ul className="pl-5 my-2 space-y-1 list-disc">{children}</ul>,
                        li: ({ children }) => <li className="text-gray-700">{children}</li>,
                      }}
                    >
                      {suggestion}
                    </ReactMarkdown>
                  </div>
                ) : (
                  <p className="text-base md:text-sm text-gray-500 italic pr-10 md:pr-0">
                    Chưa có gợi ý nào cho bước này.
                  </p>
                )}
              </div>
            </div>

          </div>
        </div>
      </Transition>
    </>
  );
}