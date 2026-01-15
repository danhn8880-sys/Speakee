

const TOKEN_KEY = 'access_token';
const REFRESH_TOKEN_KEY = 'refresh_token';




const cookieUtils = {
  /**
   * Set cookie với các options bảo mật
   */
  set(name: string, value: string, days: number = 7): void {
    const expires = new Date();
    expires.setTime(expires.getTime() + days * 24 * 60 * 60 * 1000);
    
    // Set cookie với các flags bảo mật
    // Lưu ý: httpOnly và secure chỉ có thể set từ backend
    // Frontend chỉ có thể set regular cookies
    const cookieString = `${name}=${value}; expires=${expires.toUTCString()}; path=/; SameSite=Strict${import.meta.env.PROD ? '; Secure' : ''}`;
    document.cookie = cookieString;
  },

  /**
   * Get cookie value
   */
  get(name: string): string | null {
    const nameEQ = name + '=';
    const ca = document.cookie.split(';');
    
    for (let i = 0; i < ca.length; i++) {
      let c = ca[i];
      while (c.charAt(0) === ' ') c = c.substring(1, c.length);
      if (c.indexOf(nameEQ) === 0) {
        return c.substring(nameEQ.length, c.length);
      }
    }
    return null;
  },

  /**
   * Remove cookie
   */
  remove(name: string): void {
    document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;`;
  },
};

/**
 * Lưu JWT token
 * Sử dụng cookies nếu USE_COOKIES=true, ngược lại dùng localStorage
 */
export const setToken = (token: string, expiresInDays: number = 7): void => {
    cookieUtils.set(TOKEN_KEY, token, expiresInDays);
  }

/**
 * Lấy JWT token
 * Ưu tiên cookies nếu USE_COOKIES=true
 */
export const getToken = (): string | null => {
    const cookieToken = cookieUtils.get(TOKEN_KEY);
    if (cookieToken) return cookieToken;
    return null;
};

/**
 * Xóa JWT token
 */
export const removeToken = (): void => {
    cookieUtils.remove(TOKEN_KEY);
    cookieUtils.remove(REFRESH_TOKEN_KEY);
};

/**
 * Kiểm tra xem có token hay không
 */
export const hasToken = (): boolean => {
  return getToken() !== null;
};

/**
 * Lưu refresh token
 */
export const setRefreshToken = (token: string, expiresInDays: number = 30): void => {
    cookieUtils.set(REFRESH_TOKEN_KEY, token, expiresInDays);
};

/**
 * Lấy refresh token
 */
export const getRefreshToken = (): string | null => {
    return cookieUtils.get(REFRESH_TOKEN_KEY);
};



