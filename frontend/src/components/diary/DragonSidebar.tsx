import React from 'react';

const dragonStyles = `
  @keyframes dragonFloat { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-10px); } }
  @keyframes babyBounce { 0%, 100% { transform: translateY(0) scale(1); } 50% { transform: translateY(-8px) scale(1.05); } }
  @keyframes flapLeft { 0%, 100% { transform: rotate(10deg); } 50% { transform: rotate(-10deg); } }
  @keyframes flapRight { 0%, 100% { transform: rotate(-10deg); } 50% { transform: rotate(10deg); } }
  @keyframes fireBlast { 
    0% { transform: translate(0,0) scale(0.2); opacity: 0; } 
    15% { opacity: 1; } 
    100% { transform: translate(50px, -30px) scale(3.0); opacity: 0; } 
  }
  @keyframes spinRays { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
  @keyframes crownBounce { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }
  @keyframes confettiFall { 
    0% { transform: translateY(-20px) rotate(0deg); opacity: 1; } 
    100% { transform: translateY(180px) rotate(360deg); opacity: 0; } 
  }

  .anim-float { animation: dragonFloat 3.5s ease-in-out infinite; }
  .anim-bounce { animation: babyBounce 1.5s ease-in-out infinite; }
  .wing-l { animation: flapLeft 0.8s ease-in-out infinite; transform-origin: 65px 115px; } 
  .wing-r { animation: flapRight 0.8s ease-in-out infinite; transform-origin: 135px 115px; }
  .fire-particle { animation: fireBlast 1s ease-out infinite; transform-origin: center; }
  .rays-spin { animation: spinRays 10s linear infinite; transform-origin: center; }
  .confetti-p { animation: confettiFall 2.5s linear infinite; }
  .crown-anim { animation: crownBounce 2s ease-in-out infinite; }
`;

const MascotDragon = ({ stage }: { stage: string }) => {
    const C = {
      skin: "#22c55e", skinDark: "#15803d", belly: "#fde047", 
      horn: "#f97316", wing: "#86efac", blush: "#f472b6", rays: "#fef3c7"
    };
    const isVictory = stage === 'victory';

    if (stage === 'egg' || stage === 'cracking') {
        return (
            <div className="w-48 h-48 relative flex items-center justify-center mt-12">
                 <svg viewBox="0 0 100 120" className={`w-full h-full drop-shadow-xl ${stage==='cracking' ? 'animate-pulse' : ''}`}>
                    <path d="M50 10 C 20 10, 10 40, 10 70 C 10 105, 30 115, 50 115 C 70 115, 90 105, 90 70 C 90 40, 80 10, 50 10 Z" fill="#ffffff" stroke={C.skin} strokeWidth="3"/>
                    <circle cx="35" cy="50" r="8" fill={C.wing}/> <circle cx="65" cy="80" r="10" fill={C.wing}/> <circle cx="40" cy="90" r="5" fill={C.wing}/>
                    {stage === 'cracking' && <path d="M50 20 L 40 40 L 55 50 L 40 65 L 50 75" stroke="#f59e0b" strokeWidth="3" fill="none" strokeLinecap="round"/>}
                 </svg>
            </div>
        )
    }

    if (stage === 'baby') {
        return (
            <div className="w-56 h-56 relative anim-bounce flex items-center justify-center mt-20">
               <svg viewBox="0 0 200 200" className="w-full h-full overflow-visible drop-shadow-lg">
                  <path d="M60 110 Q 40 90 55 80" fill={C.wing} stroke={C.skinDark} strokeWidth="2" />
                  <path d="M140 110 Q 160 90 145 80" fill={C.wing} stroke={C.skinDark} strokeWidth="2" />
                  <ellipse cx="100" cy="130" rx="45" ry="40" fill={C.skin} stroke={C.skinDark} strokeWidth="3"/>
                  <ellipse cx="100" cy="135" rx="25" ry="25" fill={C.belly} />
                  <circle cx="100" cy="80" r="40" fill={C.skin} stroke={C.skinDark} strokeWidth="3"/>
                  <g transform="translate(100, 80)">
                     <circle cx="-15" cy="0" r="5" fill="#1e293b"/> <circle cx="15" cy="0" r="5" fill="#1e293b"/>
                     <circle cx="-20" cy="10" r="4" fill={C.blush} opacity="0.6"/> <circle cx="20" cy="10" r="4" fill={C.blush} opacity="0.6"/>
                     <path d="M-5 5 Q 0 8 5 5" stroke={C.skinDark} strokeWidth="2" fill="none" strokeLinecap="round"/>
                  </g>
               </svg>
            </div>
        )
    }

    return (
        <div className="md:w-80 md:h-80 relative anim-float md:mt-12 ">
           <svg viewBox="0 0 200 200" className="w-full h-full overflow-visible drop-shadow-2xl">
              <g className="wing-l"><path d="M65 115 Q 0 40 0 90 Q 20 100 35 125 Q 55 115 65 115 Z" fill={C.wing} stroke={C.skinDark} strokeWidth="2"/></g>
              <g className="wing-r"><path d="M135 115 Q 200 40 200 90 Q 180 100 165 125 Q 145 115 135 115 Z" fill={C.wing} stroke={C.skinDark} strokeWidth="2"/></g>
              <path d="M80 175 Q 70 200 90 200 Q 100 195 95 175" fill={C.skin} stroke={C.skinDark} strokeWidth="2"/>
              <path d="M120 175 Q 130 200 110 200 Q 100 195 105 175" fill={C.skin} stroke={C.skinDark} strokeWidth="2"/>
              <ellipse cx="100" cy="135" rx="45" ry="50" fill={C.skin} stroke={C.skinDark} strokeWidth="3"/>
              <path d="M82 115 Q 100 185 118 115" fill={C.belly} />
              <circle cx="100" cy="85" r="45" fill={C.skin} stroke={C.skinDark} strokeWidth="3"/>
              <path d="M70 55 L 55 30 L 80 45 Z" fill={C.horn} stroke={C.skinDark} strokeWidth="2"/>
              <path d="M130 55 L 145 30 L 120 45 Z" fill={C.horn} stroke={C.skinDark} strokeWidth="2"/>
              {isVictory && <g className="crown-anim" transform="translate(101, 36)"><path d="M-15 0 L -15 -15 L -5 -5 L 0 -20 L 5 -5 L 15 -15 L 15 0 Z" fill="#fbbf24" stroke="#b45309" strokeWidth="2"/></g>}
              <g transform="translate(100, 85)">
                 <path d="M-22 -8 L -5 -2" stroke={C.skinDark} strokeWidth="3" strokeLinecap="round"/>
                 <path d="M22 -8 L 5 -2" stroke={C.skinDark} strokeWidth="3" strokeLinecap="round"/>
                 <circle cx="-14" cy="2" r="6" fill="#1e293b"/> <circle cx="-16" cy="0" r="2" fill="white"/>
                 <circle cx="14" cy="2" r="6" fill="#1e293b"/> <circle cx="12" cy="0" r="2" fill="white"/>
              </g>
           </svg>
        </div>
    )
}

interface DragonSidebarProps {
    currentDays: number; // Đổi tên biến cho đúng ngữ nghĩa
}

export default function DragonSidebar({ currentDays }: DragonSidebarProps) {
    const GOAL_DAYS = 28; // Cột mốc mới là 28 ngày
    const validDays = Math.min(currentDays, GOAL_DAYS); 
    
    let stage = 'egg';
    let message = "Start Journey";
    const percent = (validDays / GOAL_DAYS) * 100;
    
    // Logic tiến hóa theo thang 28 ngày
    if (validDays <= 5) { stage = 'egg'; message = "Found a Dragon Egg!"; }
    else if (validDays <= 10) { stage = 'cracking'; message = "It's about to hatch!"; }
    else if (validDays <= 15) { stage = 'baby'; message = "A Baby Dragon!"; }
    else if (validDays <= 22) { stage = 'teen'; message = "Growing Strong!"; } 
    else if (validDays < 28) { stage = 'adult'; message = "Dragon Evolved!"; }
    else { stage = 'victory'; message = "MASTER OF DRAGONS!"; } 

    const isVictory = stage === 'victory';

    return (
        <div className="hidden md:flex flex-col bg-gray-50/50 border-r border-gray-100 h-full overflow-hidden relative">
            <style>{dragonStyles}</style>
            <div className={`flex-1 flex flex-col items-center p-8 relative ${isVictory ? 'bg-gradient-to-b from-yellow-50/50 to-orange-50/50' : ''}`}>
                 <h2 className="text-xs font-bold text-gray-400 tracking-widest uppercase mt-4 mb-2">Your Companion</h2>
                 <div className="h-[340px] w-full flex items-center justify-center">
                    <div className="scale-100 transition-transform duration-500">
                        <MascotDragon stage={stage} />
                    </div>
                 </div>
                 <div className="w-full flex flex-col items-center mt-20">
                    <h3 className={`text-2xl font-black uppercase tracking-wide text-center h-8 ${isVictory ? 'text-yellow-600' : 'text-gray-800'}`}>
                        {message}
                    </h3>
                    
                    {/* Hiển thị dạng X / 28 Days */}
                    <p className="text-sm text-gray-400 mt-2 font-bold">
                        {validDays} / {GOAL_DAYS} Days Completed
                    </p>
                    
                    <div className="w-3/4 h-3 bg-gray-200 rounded-full overflow-hidden mt-4">
                        <div className={`h-full transition-all duration-700 ${isVictory ? 'bg-yellow-500' : 'bg-green-500'}`} style={{width: `${percent}%`}}></div>
                    </div>
                 </div>
            </div>
            <div className="p-6 border-t border-gray-100 bg-white mt-auto">
               <p className="text-[10px] text-center text-gray-500 font-bold">Keep learning to grow your dragon! 🐉</p>
            </div>
        </div>
    );
}