import React from 'react'; 

interface FilterChipsProps {
  onSelectCategory: (category: string) => void;
  activeCategory: string;
  categories: string[];
  isModalOpen: boolean;
  specialTabs?: string[];
}

const ChipButton: React.FC<{
  category: string,
  isActive: boolean,
  onClick: () => void,
}> = ({ category, isActive, onClick }) => {

  const handleMouseMove = (e: React.MouseEvent<HTMLButtonElement>) => {
    const el = e.currentTarget;
    const rect = el.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const xPercent = Math.round((x / rect.width) * 100);
    const yPercent = Math.round((y / rect.height) * 100);
    el.style.setProperty('--mouse-x-percent', `${xPercent}%`);
    el.style.setProperty('--mouse-y-percent', `${yPercent}%`);
  };

  const handleMouseLeave = (e: React.MouseEvent<HTMLButtonElement>) => {
    e.currentTarget.style.setProperty('--mouse-x-percent', `50%`);
    e.currentTarget.style.setProperty('--mouse-y-percent', `50%`);
  };

  return (
    <button
      key={category}
      onClick={onClick}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      className={`flex-shrink-0 px-4 py-2 rounded-full text-sm font-medium 
                  transform transition-all duration-200
        ${
          isActive 
            ? 'bg-hologram-static shadow-lg -translate-y-0.5 z-10'
            : 'bg-white text-gray-800 shadow-sm ' + 
              'hover:btn-hologram-mouse hover:shadow-md hover:-translate-y-0.5 ' +
              'active:btn-hologram-mouse active:scale-97'
        }`}
    >
      {category}
    </button>
  );
};

const FilterChips: React.FC<FilterChipsProps> = ({ 
  onSelectCategory, 
  activeCategory, 
  categories,
  isModalOpen,
  specialTabs: _specialTabs = [],
}) => {
  
  const allCategory = categories[0];
  const otherCategories = categories.slice(1); 

  return (
    <div className={`flex items-start gap-3 mb-6 ${isModalOpen ? 'pointer-events-none' : ''}`}>
      <div className="flex-shrink-0 pt-2"> 
        <ChipButton
          category={allCategory}
          isActive={activeCategory === allCategory}
          onClick={() => onSelectCategory(allCategory)}
        />
      </div>
      <div className="flex-1 overflow-x-auto whitespace-nowrap scrollbar-hide pt-2 pb-4">
        <div className="flex gap-3">
          {otherCategories.map((category) => (
            <ChipButton
              key={category}
              category={category}
              isActive={activeCategory === category}
              onClick={() => onSelectCategory(category)}
            />
          ))}
        </div>
      </div>
    </div>
  );
};

export default FilterChips;