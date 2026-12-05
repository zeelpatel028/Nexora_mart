import React, { createContext, useContext, useEffect, useState, useCallback, useMemo } from 'react';
import {
  User,
  Store,
  LoginPayload,
  RegisterPayload,
  AuthResponse,
  PermissionModule,
  PermissionAction,
  EmployeePermissionsMap,
} from '../../api/types';
import Endpoints from '../../api/endpoints';
import storage from '../../api/storage';
import apiClient from '../../api/apiClient';

interface AuthContextType {
  user: User | null;
  store: Store | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  isOwner: boolean;
  isEmployee: boolean;
  permissions: EmployeePermissionsMap | null;
  hasPermission: (module: PermissionModule, action?: PermissionAction) => boolean;
  login: (payload: LoginPayload, options?: { postAuthDelayMs?: number }) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextType>({} as AuthContextType);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [store, setStore] = useState<Store | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const fetchMeAndStore = useCallback(async (): Promise<User | null> => {
    const me = await apiClient.get<User>(Endpoints.AUTH.ME);
    if (me) {
      await storage.setUser(me);
      if ((me as any).store) {
        await storage.setStore((me as any).store);
        setStore((me as any).store);
      }
    }
    return me;
  }, []);

  const restoreSession = useCallback(async () => {
    try {
      setIsLoading(true);
      const sessionExpiresAt = await storage.getSessionExpiresAt();
      if (sessionExpiresAt && Date.now() > sessionExpiresAt) {
        await storage.clearAuth();
        setToken(null);
        setUser(null);
        setStore(null);
        return;
      }

      const savedToken = await storage.getAuthToken();
      const savedUser = await storage.getUser();
      const savedStore = await storage.getStore();

      if (savedToken) {
        setToken(savedToken);
        if (savedUser) setUser(savedUser);
        if (savedStore) setStore(savedStore);

        // Unblock initial splash immediately when cached session exists; verify /auth/me in background
        if (savedUser) {
          setIsLoading(false);
          fetchMeAndStore()
            .then((freshUser) => {
              if (freshUser) setUser(freshUser);
            })
            .catch(async (err: any) => {
              if (err?.status === 401) {
                await storage.clearAuth();
                setToken(null);
                setUser(null);
                setStore(null);
              }
            });
          return;
        }

        try {
          const freshUser = await fetchMeAndStore();
          if (freshUser) setUser(freshUser);
        } catch (err: any) {
          if (err?.status === 401) {
            await storage.clearAuth();
            setToken(null);
            setUser(null);
            setStore(null);
          }
        }
      }
    } catch (e) {
      console.warn('Session restoration failed:', e);
    } finally {
      setIsLoading(false);
    }
  }, [fetchMeAndStore]);

  useEffect(() => {
    restoreSession();
    apiClient.setOnUnauthorized(() => {
      setToken(null);
      setUser(null);
      setStore(null);
    });
  }, [restoreSession]);

  const persistAuthResponse = async (res: AuthResponse, commitState: boolean = true) => {
    const jwt = res.access_token || res.token || null;
    if (jwt) {
      await storage.setAuthToken(jwt);
      const refreshMs =
        typeof (res as any).refresh_expires_in === 'number' && (res as any).refresh_expires_in > 0
          ? (res as any).refresh_expires_in * 1000
          : 3 * 24 * 60 * 60 * 1000;
      await storage.setSessionExpiresAt(Date.now() + refreshMs);
    }
    if (res.refresh_token) await storage.setRefreshToken(res.refresh_token);
    if (res.user) await storage.setUser(res.user);
    if (res.store) await storage.setStore(res.store);
    if (commitState) {
      setToken(jwt);
      setUser(res.user);
      if (res.store) setStore(res.store);
    }
    return jwt;
  };

  const login = async (payload: LoginPayload, options?: { postAuthDelayMs?: number }) => {
    const res = await apiClient.post<AuthResponse>(Endpoints.AUTH.LOGIN, {
      email: payload.email.trim().toLowerCase(),
      password: payload.password,
    });
    const jwt = await persistAuthResponse(res, false);
    await storage.clearLoginLockout();
    const delayMs = options?.postAuthDelayMs ?? 0;
    if (delayMs > 0) {
      await new Promise((resolve) => setTimeout(resolve, delayMs));
    }
    setToken(jwt);
    setUser(res.user);
    if (res.store) setStore(res.store);
  };

  const register = async (payload: RegisterPayload) => {
    const res = await apiClient.post<AuthResponse>(Endpoints.AUTH.REGISTER, payload);
    await persistAuthResponse(res, true);
  };

  const logout = async () => {
    setIsLoading(true);
    try {
      try {
        await apiClient.post(Endpoints.AUTH.LOGOUT);
      } catch {}
      await storage.clearAuth();
    } finally {
      setToken(null);
      setUser(null);
      setStore(null);
      setIsLoading(false);
    }
  };

  const refreshProfile = async () => {
    try {
      const freshUser = await fetchMeAndStore();
      if (freshUser) setUser(freshUser);
    } catch {}
  };

  const isEmployee = useMemo(() => {
    if (!user) return false;
    return (
      String(user.account_type || '').toLowerCase() === 'employee' ||
      String(user.role || '').toLowerCase() === 'employee'
    );
  }, [user]);

  const isOwner = useMemo(() => Boolean(user) && !isEmployee, [user, isEmployee]);

  const permissions = useMemo<EmployeePermissionsMap | null>(
    () => (user?.permissions ? user.permissions : null),
    [user]
  );

  const hasPermission = useCallback(
    (module: PermissionModule, action: PermissionAction = 'view'): boolean => {
      if (!user) return false;
      if (!isEmployee) return true;
      const modPerms = permissions?.[module];
      if (!modPerms) return false;
      return Boolean(modPerms[action]);
    },
    [user, isEmployee, permissions]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        store,
        token,
        isAuthenticated: Boolean(token && user),
        isLoading,
        isOwner,
        isEmployee,
        permissions,
        hasPermission,
        login,
        register,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
export default AuthContext;
