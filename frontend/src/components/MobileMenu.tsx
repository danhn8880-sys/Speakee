import { NavLink } from 'react-router-dom';
import { ClockIcon, XMarkIcon } from '@heroicons/react/24/outline';
import { Transition } from '@headlessui/react'; 
import React from 'react';
// "Gần đây"
const recentItems = [
  { name: 'Phỏng vấn thực tập sinh', href: '#' },
  { name: 'Báo cáo trễ deadline', href: '#' },
];

interface MobileMenuProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function MobileMenu({ isOpen, onClose }: MobileMenuProps) {
  return (
    <Transition show={isOpen} as={React.Fragment}>
      <div className="fixed inset-0 z-40 flex">
        <Transition.Child
          as={React.Fragment}
          enter="transition-opacity ease-linear duration-300"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="transition-opacity ease-linear duration-300"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <div 
            className="fixed inset-0 bg-gray-600/75 backdrop-blur-sm" 
            onClick={onClose} 
          />
        </Transition.Child>

        {/* 2. Nội dung Menu (trượt từ trái sang) */}
        <Transition.Child
          as={React.Fragment}
          enter="transition ease-in-out duration-300 transform"
          enterFrom="-translate-x-full"
          enterTo="translate-x-0"
          leave="transition ease-in-out duration-300 transform"
          leaveFrom="translate-x-0"
          leaveTo="-translate-x-full"
        >
          <div className="relative flex-1 flex flex-col max-w-xs w-full 
                          bg-white p-4">
            
            {/* Nút đóng (X) */}
            <div className="absolute top-0 right-0 pt-2 pr-2">
              <button
                type="button"
                className="ml-1 flex items-center justify-center h-10 w-10 rounded-full 
                           focus:outline-none focus:ring-2 focus:ring-inset focus:ring-primary-500"
                onClick={onClose}
              >
                <XMarkIcon className="h-6 w-6 text-gray-700" />
              </button>
            </div>

            {/* Tiêu đề (Logo) */}
            <div className="flex-shrink-0 flex items-center px-2 mt-4">
              <span className="text-2xl font-bold text-gray-900">
                Speakee AI
              </span>
            </div>

            {/* 3. Mục "Gần đây"*/}
            <div className="mt-8">
              <h3 className="px-3 text-xs font-semibold uppercase text-gray-500 tracking-wider">
                Gần đây
              </h3>
              <ul className="mt-2 space-y-1">
                {recentItems.map((item) => (
                  <li key={item.name}>
                    <NavLink
                      to={item.href}
                      className="group flex items-center px-3 py-2 text-sm font-medium rounded-md
                                 text-gray-600 hover:bg-gray-100 hover:text-gray-900"
                    >
                      <ClockIcon className="mr-3 h-5 w-5 text-gray-400" />
                      <span className="truncate">{item.name}</span>
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </Transition.Child>
      </div>
    </Transition>
  );
}