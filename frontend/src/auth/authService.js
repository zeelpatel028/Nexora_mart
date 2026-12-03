/**
 * Authentication Service
 * Manages real JWT authentication, token storage, and registration flows.
 */
import authApi from '../api/auth.api';
import {
  setStoredToken,
  getStoredToken,
  setStoredRefreshToken,
  getStoredRefreshToken,
  clearStoredAuth,
} from '../api/client';

const USER_KEY = 'nmart_auth_user';

export const authService = {
  async login({ email, password }) {
    const normalizedEmail = email.trim().toLowerCase();
    const data = await authApi.login({ email: normalizedEmail, password });
    const accessToken = data?.access_token || data?.token;
    if (accessToken) setStoredToken(accessToken);
    if (data?.refresh_token) setStoredRefreshToken(data.refresh_token);
    if (data?.user) {
      localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    }
    return data;
  },

  async register(registrationData) {
    const { confirmPassword: _confirmPassword, ...payload } = registrationData;
    const normalizedEmail = payload.email?.trim().toLowerCase();
    const data = await authApi.register({
      firstName: payload.firstName?.trim(),
      surname: payload.surname?.trim(),
      email: normalizedEmail,
      phone: payload.phone?.trim(),
      storeType: payload.storeType?.trim(),
      store_type_code: payload.store_type_code?.trim(),
      password: payload.password,
    });
    const accessToken = data?.access_token || data?.token;
    if (accessToken) setStoredToken(accessToken);
    if (data?.refresh_token) setStoredRefreshToken(data.refresh_token);
    if (data?.user) {
      localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    }
    return data;
  },

  async getProfile() {
    try {
      const user = await authApi.me();
      if (user) {
        localStorage.setItem(USER_KEY, JSON.stringify(user));
      }
      return user;
    } catch (err) {
      if (err.status === 401) {
        clearStoredAuth();
        throw err;
      }
      if (err.status === 0) {
        const stored = this.getCurrentUser();
        if (stored) return stored;
      }
      throw err;
    }
  },

  async forgotPassword(email) {
    return await authApi.forgotPassword(email.trim().toLowerCase());
  },

  async verifyOtp(email, otp) {
    return await authApi.verifyOtp(email.trim().toLowerCase(), otp.trim());
  },

  async resetPassword(email, otp, newPassword) {
    return await authApi.resetPassword(email.trim().toLowerCase(), otp.trim(), newPassword);
  },

  async updateProfile(profileData) {
    const user = await authApi.updateProfile(profileData);
    if (user) {
      localStorage.setItem(USER_KEY, JSON.stringify(user));
    }
    return user;
  },

  async logout() {
    try {
      await authApi.logout();
    } catch {
      // Clear local session regardless of network outcome
    } finally {
      clearStoredAuth();
    }
  },

  getCurrentUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },

  isAuthenticated() {
    return Boolean(getStoredToken() || getStoredRefreshToken());
  },
};

export default authService;
