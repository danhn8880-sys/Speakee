/// <reference types="vite/client" />
/// <reference types="vite-plugin-pwa/client" />
/// <reference types="vite-plugin-pwa/react" /> 

// Định nghĩa types cho environment variables
interface ImportMetaEnv {
  // Custom flags/URLs (Vite expose dưới dạng chuỗi)
  readonly VITE_PRODUCTION?: string; // 'true' | 'false'
  readonly VITE_BASE_URL?: string;
  readonly VITE_BASE_URL_PRODUCTION?: string;
  readonly VITE_BASE_URL_DEV?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

type ApiResponse<T> = {
    data: T 
    is_successful: boolean
    status_code: number
}

declare global {
  interface Window {
    aiSdk?: Record<string, any>;
    ywConfig?: Record<string, any>;
    ywSdk?: Record<string, any>;
  }
}
// PWA Register types
declare module 'virtual:pwa-register' {
    export interface RegisterSWOptions {
        immediate?: boolean
        onNeedRefresh?: () => void
        onOfflineReady?: () => void
        onRegistered?: (registration: ServiceWorkerRegistration | undefined) => void
        onRegisterError?: (error: any) => void
    }

    export function registerSW(options?: RegisterSWOptions): (reloadPage?: boolean) => Promise<void>
}
declare module 'virtual:pwa-register/react' {
    export function useRegisterSW(options?: import('virtual:pwa-register').RegisterSWOptions): {
        offlineReady: [boolean, (value: boolean) => void];
        needRefresh: [boolean, (value: boolean) => void];
        updateServiceWorker: (reloadPage?: boolean) => Promise<void>;
    }
}

// Image imports
declare module '*.svg' {
    const content: string
    export default content
}

declare module '*.png' {
    const content: string
    export default content
}

declare module '*.jpg' {
    const content: string
    export default content
}

declare module '*.jpeg' {
    const content: string
    export default content
}

declare module '*.gif' {
    const content: string
    export default content
}

declare module '*.webp' {
    const content: string
    export default content
}
