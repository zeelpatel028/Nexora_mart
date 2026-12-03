import apiClient from './client';
import { API_ENDPOINTS } from './endpoints';

export const authApi = {
  login: (credentials) => apiClient.post(API_ENDPOINTS.AUTH.LOGIN, credentials),
  register: (payload) => apiClient.post(API_ENDPOINTS.AUTH.REGISTER, payload),
  refresh: (refreshToken) => apiClient.post(API_ENDPOINTS.AUTH.REFRESH, { refresh_token: refreshToken }),
  me: () => apiClient.get(API_ENDPOINTS.AUTH.ME, { skipDedup: true }),
  updateProfile: (payload) => apiClient.put(API_ENDPOINTS.AUTH.UPDATE_PROFILE, payload),
  forgotPassword: (email) => apiClient.post(API_ENDPOINTS.AUTH.FORGOT_PASSWORD, { email }),
  verifyOtp: (email, otp) => apiClient.post(API_ENDPOINTS.AUTH.VERIFY_OTP, { email, otp }),
  resetPassword: (email, otp, newPassword) =>
    apiClient.post(API_ENDPOINTS.AUTH.RESET_PASSWORD, { email, otp, newPassword }),
  logout: () => apiClient.post(API_ENDPOINTS.AUTH.LOGOUT, {}),
};

export default authApi;
