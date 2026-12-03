import React from 'react';
import { useAuth } from '../hooks/useAuth';
import { Loader } from '../components/common/Loader';

export const ProtectedRoute = ({ children, allowedStoreType = null, fallback = null }) => {
  const { isAuthenticated, isInitializing, storeType } = useAuth();

  if (isInitializing) {
    return (
      <div style={{ minHeight: '60vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <Loader size={32} text="Verifying session..." />
      </div>
    );
  }

  if (!isAuthenticated) {
    return fallback;
  }

  if (allowedStoreType && storeType !== allowedStoreType) {
    return fallback;
  }

  return children;
};

export default ProtectedRoute;
