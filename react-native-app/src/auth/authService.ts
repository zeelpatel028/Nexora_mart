import authApi from '../api/auth.api';
import storage from '../api/storage';
import { LoginPayload, RegisterPayload } from '../api/types';

export const authService = {
  login: (payload: LoginPayload) => authApi.login(payload),
  register: (payload: RegisterPayload) => authApi.register(payload),
  getProfile: () => authApi.me(),
  logout: async () => {
    try {
      await authApi.logout();
    } catch {
      // Ignore network error on logout
    } finally {
      await storage.clearAuth();
    }
  },
};

export default authService;
