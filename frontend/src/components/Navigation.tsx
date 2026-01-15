import { NavLink } from 'react-router-dom'

export default function Navigation() {
  return (
    <nav className="fixed top-0 left-0 right-0 z-50
                   bg-gray-900/95 backdrop-blur-md
                   border-b border-white/10
                   pt-[env(safe-area-inset-top)]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col sm:flex-row items-center justify-between py-3 sm:py-4 gap-3 sm:gap-0">
          <div className="flex items-center gap-2 text-primary-400">
            <span className="text-2xl">📚</span>
            <span className="text-xl font-bold">English AI</span>
          </div>
          
          <div className="flex items-center gap-2 flex-wrap justify-center">
            <NavLink 
              to="/" 
              end
              className={({ isActive }) =>
                `px-4 py-2 rounded-lg font-medium text-sm
                transition-all duration-200
                ${isActive 
                  ? 'bg-primary-500/20 text-primary-400' 
                  : 'text-gray-300 hover:text-white hover:bg-white/5'
                }`
              }
            >
              Trang chủ
            </NavLink>
            <NavLink 
              to="/about"
              className={({ isActive }) =>
                `px-4 py-2 rounded-lg font-medium text-sm
                transition-all duration-200
                ${isActive 
                  ? 'bg-primary-500/20 text-primary-400' 
                  : 'text-gray-300 hover:text-white hover:bg-white/5'
                }`
              }
            >
              About
            </NavLink>
            <NavLink 
              to="/features"
              className={({ isActive }) =>
                `px-4 py-2 rounded-lg font-medium text-sm
                transition-all duration-200
                ${isActive 
                  ? 'bg-primary-500/20 text-primary-400' 
                  : 'text-gray-300 hover:text-white hover:bg-white/5'
                }`
              }
            >
              Features
            </NavLink>
            <NavLink 
              to="/contact"
              className={({ isActive }) =>
                `px-4 py-2 rounded-lg font-medium text-sm
                transition-all duration-200
                ${isActive 
                  ? 'bg-primary-500/20 text-primary-400' 
                  : 'text-gray-300 hover:text-white hover:bg-white/5'
                }`
              }
            >
              Contact
            </NavLink>
          </div>
        </div>
      </div>
    </nav>
  )
}
