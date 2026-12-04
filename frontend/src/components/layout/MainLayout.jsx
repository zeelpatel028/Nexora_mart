import React from 'react';
import { useRouter } from '../../routes/useRouter';

const NON_DASHBOARD_PATHS = new Set([
  '/',
  '/splash',
  '/login',
  '/register',
  '/forgot-password',
  '/401',
  '/unauthorized',
  '/403',
  '/forbidden',
  '/404',
  '/not-found',
  '/429',
  '/rate-limit',
  '/500',
  '/server-error',
  '/502',
  '/bad-gateway',
  '/503',
  '/maintenance',
  '/504',
  '/timeout',
]);

export const MainLayout = ({ children }) => {
  const { currentPath } = useRouter();
  const normalized = (currentPath || '/').toLowerCase().split('?')[0].replace(/\/+$/, '') || '/';
  const isDashboard = !NON_DASHBOARD_PATHS.has(normalized);

  // Dashboard takes 100% edge-to-edge full width and its own modern scrolling layout
  if (isDashboard) {
    return <div className="admin-app-root">{children}</div>;
  }

  // Auth & Splash screens use centered viewport container
  return (
    <div className="app-viewport-root">
      <main className="main-display-area">
        {children}
      </main>
    </div>
  );
};

export default MainLayout;
