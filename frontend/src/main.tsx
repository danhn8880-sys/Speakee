import { createRoot } from 'react-dom/client';
import { HelmetProvider } from 'react-helmet-async';
import { GoogleOAuthProvider } from '@react-oauth/google';
import './index.css';
import App from './App.tsx';

const rootElement = document.getElementById('root');
if (!rootElement) throw new Error('Failed to find the root element');

document.documentElement.classList.remove('dark');

createRoot(rootElement).render(
  <GoogleOAuthProvider clientId={import.meta.env.VITE_GOOGLE_CLIENT_ID || ""}>
    <HelmetProvider>
      <App />
    </HelmetProvider>
  </GoogleOAuthProvider>
);

// Hide/remove preloader after React mounts
const preloader = document.getElementById('app-preloader');
if (preloader) {
  preloader.classList.add('preloader-hidden');
  window.setTimeout(() => preloader.remove(), 250);
}