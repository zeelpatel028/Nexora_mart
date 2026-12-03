import apiClient from './apiClient';
import Endpoints from './endpoints';
import { AuthResponse, LoginPayload, RegisterPayload, User } from './types';

export const authApi = {
  login: (payload: LoginPayload) =>
    apiClient.post<AuthResponse>(Endpoints.AUTH.LOGIN, {
      email: payload.email.trim().toLowerCase(),
      password: payload.password,
    }),
  register: (payload: RegisterPayload) => apiClient.post<AuthResponse>(Endpoints.AUTH.REGISTER, payload),
  refresh: (refreshToken: string) =>
    apiClient.post<AuthResponse>(Endpoints.AUTH.REFRESH, { refresh_token: refreshToken }),
  me: () => apiClient.get<User>(Endpoints.AUTH.ME),
  updateProfile: (payload: Partial<User> & Record<string, any>) =>
    apiClient.put<User>(Endpoints.AUTH.UPDATE_PROFILE, payload),
  forgotPassword: (email: string) =>
    apiClient.post(Endpoints.AUTH.FORGOT_PASSWORD, { email: email.trim().toLowerCase() }),
  verifyOtp: (email: string, otp: string) =>
    apiClient.post(Endpoints.AUTH.VERIFY_OTP, { email: email.trim().toLowerCase(), otp: otp.trim() }),
  resetPassword: (email: string, otp: string, newPassword: string) =>
    apiClient.post(Endpoints.AUTH.RESET_PASSWORD, {
      email: email.trim().toLowerCase(),
      otp: otp.trim(),
      newPassword,
    }),
  logout: () => apiClient.post(Endpoints.AUTH.LOGOUT, {}),
};

export default authApi;
