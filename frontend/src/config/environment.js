/**
 * Frontend Environment & Backend URL Configuration
 * Reads backend URL strictly from Vite environment variables with safe dev/prod defaults.
 */
export const LOCAL_API_URL = 'http://localhost:8000/api';
export const RENDER_API_URL = 'https://nexora-mart-i996.onrender.com/api';
export const STORAGE_KEY_API = 'nmart_custom_api_url';

export function getInitialApiUrl() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY_API);
    if (import.meta.env.DEV && saved && saved.includes('onrender.com')) {
      localStorage.removeItem(STORAGE_KEY_API);
      return LOCAL_API_URL;
    }
    if (saved && saved.trim()) {
      return saved.trim().replace(/\/+$/, '');
    }
  } catch {
    // localStorage unavailable
  }

  const envUrl = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL;
  if (envUrl && envUrl.trim()) {
    return envUrl.trim().replace(/\/+$/, '');
  }

  return import.meta.env.DEV ? LOCAL_API_URL : RENDER_API_URL;
}

export function saveApiUrl(url) {
  try {
    if (url && url.trim()) {
      localStorage.setItem(STORAGE_KEY_API, url.trim().replace(/\/+$/, ''));
    } else {
      localStorage.removeItem(STORAGE_KEY_API);
    }
  } catch {
    // Ignore storage errors
  }
}

export const ENV = {
  API_BASE_URL: getInitialApiUrl(),
  IS_DEV: Boolean(import.meta.env.DEV),
  REQUEST_TIMEOUT_MS: 20000,
};

export default ENV;
