import { Fragment } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { XMarkIcon, CheckCircleIcon } from '@heroicons/react/24/solid';

interface TaskSheetProps {
    isOpen: boolean;
    onClose: () => void;
    completedTasks: string[];
    expectedTasks: string[];
}

export default function TaskSheet({ isOpen, onClose, completedTasks, expectedTasks }: TaskSheetProps) {
    return (
        <Transition appear show={isOpen} as={Fragment}>
            <Dialog as="div" className="relative z-50 md:hidden" onClose={onClose}>
                {/* Backdrop */}
                <Transition.Child
                    as={Fragment}
                    enter="ease-out duration-300"
                    enterFrom="opacity-0"
                    enterTo="opacity-100"
                    leave="ease-in duration-200"
                    leaveFrom="opacity-100"
                    leaveTo="opacity-0"
                >
                    <div className="fixed inset-0 bg-black/40" />
                </Transition.Child>

                {/* Panel */}
                <div className="fixed inset-0 flex items-end justify-center">
                    <Transition.Child
                        as={Fragment}
                        enter="ease-out duration-300"
                        enterFrom="translate-y-full"
                        enterTo="translate-y-0"
                        leave="ease-in duration-200"
                        leaveFrom="translate-y-0"
                        leaveTo="translate-y-full"
                    >
                        <Dialog.Panel className="w-full max-h-[70vh] bg-white rounded-t-3xl shadow-xl overflow-hidden">
                            {/* Handle bar */}
                            <div className="flex justify-center pt-3 pb-2">
                                <div className="w-10 h-1 bg-gray-300 rounded-full" />
                            </div>

                            {/* Header */}
                            <div className="flex items-center justify-between px-4 pb-3 border-b border-gray-100">
                                <div className="flex items-center gap-2">
                                    <CheckCircleIcon className="w-5 h-5 text-green-600" />
                                    <Dialog.Title className="text-lg font-bold text-gray-900">
                                        Nhiệm vụ
                                    </Dialog.Title>
                                    <span className="text-sm font-medium text-green-600 bg-green-100 px-2 py-0.5 rounded-full">
                                        {completedTasks.length}/{expectedTasks.length}
                                    </span>
                                </div>
                                <button
                                    onClick={onClose}
                                    className="p-2 -mr-2 text-gray-500 hover:text-gray-700"
                                >
                                    <XMarkIcon className="w-5 h-5" />
                                </button>
                            </div>

                            {/* Content */}
                            <div className="p-4 overflow-y-auto max-h-[calc(70vh-80px)]">
                                {expectedTasks.length > 0 ? (
                                    <ul className="space-y-3">
                                        {expectedTasks.map((task, index) => {
                                            const isCompleted = completedTasks.includes(task);
                                            return (
                                                <li key={index} className="flex items-start gap-3 p-3 bg-gray-50 rounded-xl">
                                                    {isCompleted ? (
                                                        <CheckCircleIcon className="w-6 h-6 text-green-500 flex-shrink-0" />
                                                    ) : (
                                                        <div className="w-6 h-6 rounded-full border-2 border-gray-300 flex-shrink-0" />
                                                    )}
                                                    <span className={`text-sm ${isCompleted ? "text-green-700 font-medium" : "text-gray-600"}`}>
                                                        {task}
                                                    </span>
                                                </li>
                                            );
                                        })}
                                    </ul>
                                ) : (
                                    <p className="text-sm italic text-gray-500 text-center py-4">
                                        Không có nhiệm vụ nào cho scenario này.
                                    </p>
                                )}
                            </div>
                        </Dialog.Panel>
                    </Transition.Child>
                </div>
            </Dialog>
        </Transition>
    );
}
