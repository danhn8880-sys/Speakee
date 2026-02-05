import { Link } from 'react-router-dom'
import { useEffect } from 'react'

export default function NotFoundPage() {
  useEffect(() => {
    document.title = '404 - Không tìm thấy - Speakee';
    return () => { document.title = 'Speakee'; };
  }, []);
  return (
    <div className="flex items-center justify-center h-screen flex-col">
      <h1 className="text-9xl font-bold mb-4 text-primary-400">404</h1>
      <h2 className="text-3xl font-semibold mb-8">Oops! Trang không tồn tại</h2>
      
      <div className="card max-w-2xl mx-auto mb-8">
        <p className="text-black mb-6">
          Trang bạn đang tìm kiếm không tồn tại hoặc đã bị di chuyển.
        </p>
        
        <div className="flex flex-wrap gap-4 justify-center">
          <Link to="/" className="btn btn-primary">
            🏠 Trang chủ
          </Link>
          <Link to="/about" className="btn btn-secondary">
            📚 About
          </Link>
          <Link to="/features" className="btn btn-secondary">
            ✨ Features
          </Link>
          <Link to="/contact" className="btn btn-secondary">
            📧 Contact
          </Link>
        </div>
      </div>
    </div>
  )
}
