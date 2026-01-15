import React from 'react';
import { XMarkIcon } from '@heroicons/react/24/outline';
import { Scenario } from '@/types/scenario';
import { 
  CheckBadgeIcon, 
  ClipboardDocumentCheckIcon,
  UserIcon,
  SparklesIcon
} from '@heroicons/react/24/outline';
import { useNavigate } from 'react-router-dom';

interface ScenarioModalProps {
  scenario: Scenario;
  onClose: () => void;
}

const InfoSection: React.FC<{ 
  icon: React.ElementType; 
  title: string; 
  children: React.ReactNode 
}> = ({ icon: Icon, title, children }) => (
  <div className="flex items-start">
    <Icon className="h-5 w-5 text-primary-500 flex-shrink-0 mt-0.5" />
    <div className="flex-1 ml-3">
      <h3 className="text-sm font-semibold text-gray-900">{title}</h3>
      {children}
    </div>
  </div>
);

const ScenarioModal: React.FC<ScenarioModalProps> = ({ scenario, onClose }) => {
  const navigate = useNavigate();

  const handleStartScenario = () => {
    navigate(`/scenario/${scenario.id}`);
  };

  return (
    <div
      onClick={(e) => e.stopPropagation()}
      onMouseDown={(e) => e.preventDefault()}
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in" 
    >
      <div 
        onClick={(e) => e.stopPropagation()}
        onMouseDown={(e) => e.preventDefault()}
        className="relative bg-white rounded-2xl shadow-2xl overflow-hidden
                   w-full max-w-lg mx-auto h-auto max-h-[90vh] flex flex-col
                   animate-slide-up" 
      >
        <button
          onClick={onClose}
          onMouseDown={(e) => e.stopPropagation()}
          className="absolute top-3 right-3 z-10 p-1.5 rounded-full
                     bg-gray-100/80 hover:bg-gray-200 transition-colors"
        >
          <XMarkIcon className="w-5 h-5 text-gray-700" />
        </button>

        {/* Header with image */}
        {scenario.img_url && (
          <div className="relative h-32 overflow-hidden">
            <img 
              src={scenario.img_url} 
              alt={scenario.title}
              className="w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent" />
          </div>
        )}

        <div 
          onMouseDown={(e) => e.stopPropagation()}
          className="flex flex-col w-full p-6 overflow-y-auto"
        >
          <h2 className="pr-10 mb-4 text-2xl font-bold text-gray-900">
            {scenario.title}
          </h2>

          <div className="space-y-5">
            {/* Roles */}
            <InfoSection icon={UserIcon} title="Vai trò của bạn:">
              <p className="mt-1 text-sm text-gray-600">
                {scenario.user_role}
              </p>
            </InfoSection>

            <InfoSection icon={SparklesIcon} title="Vai trò của AI:">
              <p className="mt-1 text-sm text-gray-600">
                {scenario.ai_role}
              </p>
            </InfoSection>

            {/* Extra description if exists */}
            {scenario.extra_description && (
              <InfoSection icon={CheckBadgeIcon} title="Bối cảnh:">
                <p className="mt-1 text-sm text-gray-600">
                  {scenario.extra_description}
                </p>
              </InfoSection>
            )}

            {/* Expected results / Tasks */}
            <InfoSection icon={ClipboardDocumentCheckIcon} title="Mục tiêu cần đạt:">
              {scenario.expected_result && scenario.expected_result.length > 0 ? (
                <ul className="list-disc list-outside space-y-1.5 text-sm text-gray-600 pl-5 mt-2">
                  {scenario.expected_result.map((task, index) => (
                    <li key={index} className="leading-relaxed">
                      {task}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-1 text-sm text-gray-500">Không có mục tiêu cụ thể.</p>
              )}
            </InfoSection>
          </div>

          <button
            onClick={handleStartScenario}
            className="w-full py-3 mt-8 font-semibold text-white transition-all duration-300 rounded-lg shadow-md bg-gradient-to-r from-orange-500 to-pink-500 hover:from-orange-600 hover:to-pink-600 hover:shadow-lg"
          >
            Bắt đầu kịch bản này
          </button>
        </div>
      </div>
    </div>
  );
};

export default ScenarioModal;