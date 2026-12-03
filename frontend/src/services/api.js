/**
 * Centralized Axios API Client Bridge.
 * Re-exports src/api/client.js so existing imports in src/services/* use Axios cleanly.
 */
import apiClient, {
  getStoredToken,
  setStoredToken,
  getStoredRefreshToken,
  setStoredRefreshToken,
  clearStoredAuth,
  getActiveApiUrl,
  setActiveApiUrl,
} from '../api/client';

export {
  getStoredToken,
  setStoredToken,
  getStoredRefreshToken,
  setStoredRefreshToken,
  clearStoredAuth,
  getActiveApiUrl,
  setActiveApiUrl,
};

export async function request(endpoint, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  let data;
  if (options.body) {
    try {
      data = typeof options.body === 'string' ? JSON.parse(options.body) : options.body;
    } catch {
      data = options.body;
    }
  }
  const config = {
    headers: options.headers,
    params: options.params,
  };
  if (method === 'GET') return apiClient.get(endpoint, config);
  if (method === 'POST') return apiClient.post(endpoint, data, config);
  if (method === 'PUT') return apiClient.put(endpoint, data, config);
  if (method === 'PATCH') return apiClient.patch(endpoint, data, config);
  if (method === 'DELETE') return apiClient.delete(endpoint, config);
  return apiClient.axiosInstance.request({ url: endpoint, method, data, ...config }).then((r) => r.data);
}

export default apiClient;
