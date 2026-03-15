import React from 'react';
import { ArrowRightIcon } from '@heroicons/react/24/outline'; 
import { Scenario } from '@/types/scenario';

interface ScenarioCardProps {
  scenario: Scenario;
  onViewDetails: () => void; 
}

const ScenarioCard: React.FC<ScenarioCardProps> = ({
  scenario,
  onViewDetails, 
}) => {
  const tasksCount = scenario.expected_result?.length || 0;
  
  return (
    <div 
      className="group relative rounded-2xl shadow-lg md:hover:shadow-2xl
                 transition-all duration-300 ease-out
                 overflow-hidden
                 cursor-pointer md:hover:-translate-y-2
                 focus-visible:outline-none focus-visible:ring-2 
                 focus-visible:ring-orange-500 focus-visible:ring-offset-4
                 w-full h-full bg-white
                 active:scale-[0.98] 
                 flex flex-col" 
      tabIndex={0} 
    >
      {/* === PHẦN ẢNH === */}
      <div className="relative flex-shrink-0 h-20 overflow-hidden md:h-24 rounded-t-2xl">
        <div className="absolute inset-0 z-10 bg-gradient-to-br from-orange-500/10 to-purple-500/10"></div>
          <img 
            src={scenario.img_url} 
            alt={scenario.title} 
            className="object-cover w-full h-full transition-all duration-700 group-hover:scale-110 group-hover:rotate-2" 
          />
          {/* Badge "Đã làm" */}
          {scenario.is_done === 1 && (
            <div className="absolute z-20 top-2 left-2">
              <div className="bg-emerald-500 text-white px-2 py-0.5 rounded-full shadow-md flex items-center gap-1">
                <span className="text-[9px] md:text-[10px] font-bold">✓ Đã làm</span>
              </div>
            </div>
          )}
          <div className="absolute z-20 top-2 right-2">
            <div className="bg-white/95 backdrop-blur-sm px-2 py-0.5 rounded-full shadow-md flex items-center gap-1 
                          transform transition-all duration-500">
              <div className="w-1 h-1 bg-green-500 rounded-full animate-pulse"></div>
              <span className="text-[9px] md:text-xs font-semibold text-gray-700">{tasksCount} Tasks</span>
            </div>
          </div>
      </div>
      
      {/* === PHẦN NỘI DUNG === */}
      <div className="flex flex-col flex-1 min-h-0 p-2 md:p-3">       
        <div className="flex-1 flex flex-col space-y-1.5 md:space-y-2.5">
          <div className="flex items-center justify-center min-h-[1.75rem] md:min-h-[2.2rem]">
            <h3 className="text-[11px] md:text-base font-bold text-gray-900 leading-[1.3] text-center px-1.5 line-clamp-2">
              {scenario.title}
            </h3>
          </div>
          
          <div className="flex flex-col space-y-1 md:space-y-1.5">
            <div className="flex items-center gap-2 bg-gradient-to-r from-orange-50 to-transparent 
                          border-l-2 border-orange-500 px-2 py-0.5 md:py-1.5 rounded-r-lg w-full">
              <span className="text-[9px] md:text-xs font-bold text-orange-600 uppercase tracking-wide w-7 flex-shrink-0">
                You:
              </span>
              <span className="text-[10px] md:text-sm font-semibold text-gray-900 leading-tight flex-1 text-center line-clamp-2">
                {scenario.user_role}
              </span>
              <span className="flex-shrink-0 w-7"></span>
            </div>
            
            <div className="flex items-center gap-2 bg-gradient-to-r from-pink-50 to-transparent 
                          border-l-2 border-pink-500 px-2 py-0.5 md:py-1.5 rounded-r-lg w-full">
              <span className="text-[9px] md:text-xs font-bold text-pink-600 uppercase tracking-wide w-7 flex-shrink-0">
                AI:
              </span>
              <span className="text-[10px] md:text-sm font-semibold text-gray-900 leading-tight flex-1 text-center line-clamp-2">
                {scenario.ai_role}
              </span>
              <span className="flex-shrink-0 w-7"></span>
            </div>
          </div>
        </div>

        {/* Nút xem chi tiết */}
        <div className="flex-shrink-0 mt-auto pt-1.5 md:pt-2">
          <button 
            onClick={(e) => {
              e.stopPropagation(); 
              onViewDetails();
            }}
            className="relative w-full group/btn overflow-hidden rounded-lg py-0.5 md:py-1.5
                       bg-gradient-to-r from-orange-400 to-pink-400
                       md:hover:from-orange-500 md:hover:to-pink-500
                       transform transition-all duration-300 hover:scale-[1.02]
                       shadow-sm md:hover:shadow-md"
          >
            <div className="absolute inset-0 transition-transform duration-1000 -translate-x-full skew-x-12 group-hover/btn:translate-x-full bg-gradient-to-r from-transparent via-white/30 to-transparent"></div>
            
            <div className="relative flex items-center justify-center gap-1.5 text-white font-semibold text-[11px] md:text-[13px]">
              <span>Xem chi tiết</span>
              <ArrowRightIcon className="w-3 h-3 transition-transform duration-300 group-hover/btn:translate-x-1" />
            </div>
          </button>
        </div>
      </div>
    </div>
  );
};

export default ScenarioCard;