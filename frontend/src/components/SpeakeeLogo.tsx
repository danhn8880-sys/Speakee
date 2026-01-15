// 1. Định nghĩa props để chấp nhận một biến thể màu sắc
interface SpeakeeLogoProps {
  variant?: 'default' | 'orange';
}

// 2. Nhận prop 'variant' và đặt giá trị mặc định là 'default'
export function SpeakeeLogo({ variant = 'default' }: SpeakeeLogoProps) {
  // 3. Định nghĩa các bảng màu
  const colors = {
    default: {
      from: "#646cff",
      to: "#61dafb",
      glow: "#61dafbaa",
    },
       orange: {
      from: "#ee0979",   
      to: "#ff6a00",   
      glow: "#ee0979aa", 
    },
  };


  // Chọn bảng màu dựa trên prop 'variant'
  const selectedColor = colors[variant];

  return (
    <div className="flex items-center justify-center mb-8 animate-logo-entrance">
      <div className="relative group">
        {/* Glow effect background - Đã cập nhật màu */}
        <div
          className="absolute inset-0 rounded-full blur-xl opacity-50 group-hover:opacity-75 animate-pulse-slow"
          style={{
            backgroundImage: `radial-gradient(circle, ${selectedColor.from}80, ${selectedColor.to}80)`,
          }}
        />

        {/* Logo container - Đã cập nhật màu viền */}
        <div
          className="relative bg-gradient-to-br from-gray-800 to-gray-900 rounded-full p-6 border-2 shadow-2xl transform transition-all duration-500 group-hover:scale-110 group-hover:rotate-6"
          style={{ borderColor: selectedColor.glow }}
        >
          {/* SVG Logo */}
          <svg
            width="80"
            height="80"
            viewBox="0 0 80 80"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            className="animate-float"
          >
            {/* ... các phần khác của SVG ... */}
            <rect
              x="30"
              y="15"
              width="20"
              height="35"
              rx="10"
              fill="url(#gradient1)"
              className="animate-pulse-gentle"
            />
            <path
              d="M 40 50 L 40 60 M 30 60 L 50 60"
              stroke="url(#gradient2)"
              strokeWidth="3"
              strokeLinecap="round"
            />
            <path
              d="M 15 30 Q 10 40 15 50"
              stroke={selectedColor.glow} // Đã cập nhật màu
              strokeWidth="2.5"
              strokeLinecap="round"
              fill="none"
              className="animate-wave-left"
            />
            <path
              d="M 65 30 Q 70 40 65 50"
              stroke={selectedColor.glow} // Đã cập nhật màu
              strokeWidth="2.5"
              strokeLinecap="round"
              fill="none"
              className="animate-wave-right"
            />
            <line
              x1="35"
              y1="25"
              x2="45"
              y2="25"
              stroke="rgba(255,255,255,0.3)"
              strokeWidth="2"
              strokeLinecap="round"
            />
            <line
              x1="35"
              y1="32"
              x2="45"
              y2="32"
              stroke="rgba(255,255,255,0.3)"
              strokeWidth="2"
              strokeLinecap="round"
            />
            <line
              x1="35"
              y1="39"
              x2="45"
              y2="39"
              stroke="rgba(255,255,255,0.3)"
              strokeWidth="2"
              strokeLinecap="round"
            />
            {/* Gradients - Đã cập nhật màu */}
            <defs>
              <linearGradient id="gradient1" x1="30" y1="15" x2="50" y2="50">
                <stop offset="0%" stopColor={selectedColor.from} />
                <stop offset="100%" stopColor={selectedColor.to} />
              </linearGradient>
              <linearGradient id="gradient2" x1="30" y1="50" x2="50" y2="60">
                <stop offset="0%" stopColor={selectedColor.from} />
                <stop offset="100%" stopColor={selectedColor.to} />
              </linearGradient>
            </defs>
          </svg>
        </div>
      </div>

      {/* Brand name with animation - Đã cập nhật màu */}
      <div className="ml-4">
        <h1
          className="text-3xl font-bold text-transparent bg-clip-text animate-text-shimmer"
          style={{
            backgroundImage: `linear-gradient(to right, ${selectedColor.from}, ${selectedColor.to})`,
          }}
        >
          Speakee
        </h1>
        <p className="text-sm text-gray-400 mt-1 animate-fade-in-up">English AI Learning</p>
      </div>
    </div>
  );
}