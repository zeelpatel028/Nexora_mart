import React, { useState, useEffect, useMemo } from 'react';
import { AuthContext } from '../contexts/authContextInstance';
import { authService } from './authService';
import { resolveCanonicalStoreType } from '../constants/storeTypes';

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => {
    try {
      return authService.getCurrentUser();
    } catch {
      return null;
    }
  });
  const [isInitializing, setIsInitializing] = useState(() => {
    try {
      return authService.isAuthenticated() && !authService.getCurrentUser();
    } catch {
      return false;
    }
  });

  useEffect(() => {
    let isMounted = true;
    const verifySession = async () => {
      if (authService.isAuthenticated()) {
        try {
          const profile = await authService.getProfile();
          if (isMounted && profile) {
            setUser(profile);
          }
        } catch {
          if (isMounted) {
            setUser(null);
          }
        }
      }
      if (isMounted) {
        setIsInitializing(false);
      }
    };
    verifySession();
    return () => {
      isMounted = false;
    };
  }, []);

  const login = async (credentials) => {
    const response = await authService.login(credentials);
    if (response?.user) {
      setUser(response.user);
    }
    return response;
  };

  const register = async (data) => {
    const response = await authService.register(data);
    if (response?.user) {
      setUser(response.user);
    }
    return response;
  };

  const logout = async () => {
    await authService.logout();
    setUser(null);
  };

  const refreshProfile = async () => {
    const profile = await authService.getProfile();
    if (profile) setUser(profile);
    return profile;
  };

  const storeType = useMemo(() => {
    if (!user) return 'grocery';
    const raw =
      user?.storeTypeCode ||
      user?.store?.store_type?.code ||
      user?.store?.store_type?.name ||
      user?.storeType ||
      user?.store_type ||
      'grocery';
    return resolveCanonicalStoreType(raw);
  }, [user]);

  const value = {
    user,
    storeType,
    isAuthenticated: Boolean(user),
    isInitializing,
    login,
    register,
    logout,
    refreshProfile,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export default AuthProvider;
