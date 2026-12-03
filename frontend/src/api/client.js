/**
 * Centralized Axios API Client
 * Features:
 * - Environment-based base URL configuration
 * - Bearer JWT injection
 * - Concurrent-safe access-token refresh queueing on 401
 * - In-flight GET deduplication to prevent duplicate network requests
 * - Unified error handling for 401, 403, 404, 422, 429, 500
 */
import axios from 'axios';
import { getInitialApiUrl, saveApiUrl, ENV } from '../config/environment';
import { normalizeApiError } from './apiHandlers';

const TOKEN_KEY = 'nmart_auth_token';
const REFRESH_TOKEN_KEY = 'nmart_refresh_token';
const USER_KEY = 'nmart_auth_user';

let currentApiBaseUrl = getInitialApiUrl();
let isRefreshing = false;
let failedQueue = [];
const inflightGets = new Map();

export const getStoredToken = () => {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
};

export const setStoredToken = (token) => {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Ignore
  }
};

export const getStoredRefreshToken = () => {
  try {
    return localStorage.getItem(REFRESH_TOKEN_KEY);
  } catch {
    return null;
  }
};

export const setStoredRefreshToken = (token) => {
  try {
    if (token) localStorage.setItem(REFRESH_TOKEN_KEY, token);
    else localStorage.removeItem(REFRESH_TOKEN_KEY);
  } catch {
    // Ignore
  }
};

export const clearStoredAuth = () => {
  setStoredToken(null);
  setStoredRefreshToken(null);
  try {
    localStorage.removeItem(USER_KEY);
  } catch {
    // Ignore
  }
};

export function getActiveApiUrl() {
  return currentApiBaseUrl;
}

const axiosInstance = axios.create({
  baseURL: currentApiBaseUrl,
  timeout: ENV.REQUEST_TIMEOUT_MS,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

export function setActiveApiUrl(url) {
  if (url && url.trim()) {
    currentApiBaseUrl = url.trim().replace(/\/+$/, '');
    axiosInstance.defaults.baseURL = currentApiBaseUrl;
    saveApiUrl(currentApiBaseUrl);
  }
}

const processQueue = (error, token = null) => {
  failedQueue.forEach((p) => {
    if (error) p.reject(error);
    else p.resolve(token);
  });
  failedQueue = [];
};

axiosInstance.interceptors.request.use(
  (config) => {
    const token = getStoredToken();
    if (token) {
      config.headers = config.headers || {};
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

axiosInstance.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;

    if (status === 401 && originalRequest) {
      const url = originalRequest.url || '';
      const isAuthPath =
        url.includes('/auth/login') ||
        url.includes('/auth/register') ||
        url.includes('/auth/refresh');

      if (!originalRequest._retry && !isAuthPath) {
        const refreshToken = getStoredRefreshToken();
        if (!refreshToken) {
          clearStoredAuth();
          return Promise.reject(normalizeApiError(error));
        }

        if (isRefreshing) {
          return new Promise((resolve, reject) => {
            failedQueue.push({ resolve, reject });
          }).then((newToken) => {
            originalRequest.headers.Authorization = `Bearer ${newToken}`;
            return axiosInstance(originalRequest);
          });
        }

        originalRequest._retry = true;
        isRefreshing = true;

        try {
          const res = await axios.post(
            `${currentApiBaseUrl}/auth/refresh`,
            { refresh_token: refreshToken },
            { headers: { 'Content-Type': 'application/json' } }
          );
          const data = res.data;
          const newToken = data?.access_token || data?.token;
          if (!newToken) {
            clearStoredAuth();
            processQueue(new Error('Session expired'), null);
            return Promise.reject(normalizeApiError(error));
          }
          setStoredToken(newToken);
          if (data?.refresh_token) setStoredRefreshToken(data.refresh_token);
          if (data?.user) {
            try {
              localStorage.setItem(USER_KEY, JSON.stringify(data.user));
            } catch {
              // Ignore
            }
          }
          processQueue(null, newToken);
          originalRequest.headers.Authorization = `Bearer ${newToken}`;
          return axiosInstance(originalRequest);
        } catch (refreshErr) {
          clearStoredAuth();
          processQueue(refreshErr, null);
          return Promise.reject(normalizeApiError(refreshErr));
        } finally {
          isRefreshing = false;
        }
      }
    }

    return Promise.reject(normalizeApiError(error));
  }
);

export const apiClient = {
  get: async (url, config = {}) => {
    const key = `${url}::${JSON.stringify(config.params || {})}`;
    if (!config.skipDedup && inflightGets.has(key)) {
      return inflightGets.get(key);
    }
    const reqPromise = axiosInstance
      .get(url, config)
      .then((res) => res.data)
      .finally(() => inflightGets.delete(key));

    if (!config.skipDedup) {
      inflightGets.set(key, reqPromise);
    }
    return reqPromise;
  },
  post: async (url, data, config = {}) => {
    const res = await axiosInstance.post(url, data, config);
    return res.data;
  },
  put: async (url, data, config = {}) => {
    const res = await axiosInstance.put(url, data, config);
    return res.data;
  },
  patch: async (url, data, config = {}) => {
    const res = await axiosInstance.patch(url, data, config);
    return res.data;
  },
  delete: async (url, config = {}) => {
    const res = await axiosInstance.delete(url, config);
    return res.data;
  },
  getActiveApiUrl,
  setActiveApiUrl,
  axiosInstance,
};

export default apiClient;
