/**
 * Centralized API Endpoints Registry
 * Supports both common auth/store endpoints and store-wise `/v1/<store>/<module>` endpoints.
 */
import {
  LOCAL_API_URL,
  RENDER_API_URL,
  STORAGE_KEY_API,
  getInitialApiUrl,
  saveApiUrl,
} from '../config/environment';

export { LOCAL_API_URL, RENDER_API_URL, STORAGE_KEY_API, getInitialApiUrl, saveApiUrl };
export const API_BASE_URL = getInitialApiUrl();

export function getStoreEndpoints(storeType = 'grocery') {
  const st = String(storeType || 'grocery').trim().toLowerCase();
  const base = `/v1/${st}`;
  return {
    HOME: {
      OVERVIEW: `${base}/home/overview`,
    },
    CUSTOMER: {
      PREVIEW_ID: `${base}/customer/preview-id`,
      DASHBOARD: `${base}/customer/dashboard`,
      LIST: `${base}/customer`,
      CREATE: `${base}/customer`,
      DETAIL: (id) => `${base}/customer/${id}`,
      UPDATE: (id) => `${base}/customer/${id}`,
      DELETE: (id) => `${base}/customer/${id}`,
      PAYMENT: (id) => `${base}/customer/${id}/payment`,
      STATEMENT_PDF: (id) => `${base}/customer/${id}/statement/pdf`,
    },
    SUPPLIER: {
      PREVIEW_ID: `${base}/supplier/preview-id`,
      DASHBOARD: `${base}/supplier/dashboard`,
      LIST: `${base}/supplier`,
      CREATE: `${base}/supplier`,
      DETAIL: (id) => `${base}/supplier/${id}`,
      UPDATE: (id) => `${base}/supplier/${id}`,
      DELETE: (id) => `${base}/supplier/${id}`,
      STATEMENT_PDF: (id) => `${base}/supplier/${id}/statement/pdf`,
      ORDERS_LIST: `${base}/supplier/orders`,
      ORDERS_CREATE: `${base}/supplier/orders`,
      ORDER_RECEIVE: (id) => `${base}/supplier/orders/${id}/receive`,
      ORDER_PAY: (id) => `${base}/supplier/orders/${id}/pay`,
    },
    PRODUCT: {
      PREVIEW_ID: `${base}/product/preview-id`,
      FORM_CONFIG: `${base}/product/form-config`,
      LIST: `${base}/product`,
      CREATE: `${base}/product`,
      DETAIL: (id) => `${base}/product/${id}`,
      UPDATE: (id) => `${base}/product/${id}`,
      DELETE: (id) => `${base}/product/${id}`,
      STOCK: (id) => `${base}/product/${id}/stock`,
      BATCHES: (id) => `${base}/product/${id}/batches`,
    },
    BILL: {
      MAKE_BILL: `${base}/bill/make-bill`,
      LIST: `${base}/bill/invoices`,
      DETAIL: (id) => `${base}/bill/invoices/${id}`,
      PDF: (id) => `${base}/bill/invoices/${id}/pdf`,
      DELETE: (id) => `${base}/bill/${id}`,
    },
    SETTING: {
      GET: `${base}/setting`,
      UPDATE: `${base}/setting`,
      PREFIXES: `${base}/setting/prefixes`,
    },
    REPORT: {
      SALES: `${base}/report/sales`,
      INVENTORY_VALUATION: `${base}/report/inventory-valuation`,
      SUMMARY: `${base}/report/summary`,
    },
  };
}

export const API_ENDPOINTS = {
  AUTH: {
    LOGIN: '/auth/login',
    REGISTER: '/auth/register',
    LOGOUT: '/auth/logout',
    FORGOT_PASSWORD: '/auth/forgot-password',
    VERIFY_OTP: '/auth/verify-otp',
    RESET_PASSWORD: '/auth/reset-password',
    ME: '/auth/me',
    UPDATE_PROFILE: '/auth/me',
    REFRESH: '/auth/refresh',
  },
  STORE_TYPES: {
    LIST: '/store-types',
  },
  STORES: {
    LIST: '/stores',
    CREATE: '/stores',
    MY_STORE: '/stores/my-store',
    UPDATE_MY_STORE: '/stores/my-store',
    INFO: '/stores/info',
    SWITCH: (id) => `/stores/switch/${id}`,
    CONFIGURATIONS: '/stores/configurations',
  },
  CATEGORIES: {
    LIST: '/categories',
    DETAILS: (id) => `/categories/${id}`,
    FIELDS: (id) => `/categories/${id}/fields`,
    CREATE: '/categories',
    UPDATE: (id) => `/categories/${id}`,
    DELETE: (id) => `/categories/${id}`,
  },
  BRANDS: {
    LIST: '/brands',
    CREATE: '/brands',
    DETAILS: (id) => `/brands/${id}`,
    UPDATE: (id) => `/brands/${id}`,
    DELETE: (id) => `/brands/${id}`,
  },
  PRODUCTS: {
    LIST: '/products',
    FORM_CONFIG: '/products/form-config',
    ALERTS_ACTIVE: '/products/alerts/active',
    DETAILS: (id) => `/products/${id}`,
    CREATE: '/products',
    UPDATE: (id) => `/products/${id}`,
    DELETE: (id) => `/products/${id}`,
    BATCHES: (id) => `/products/${id}/batches`,
    VARIANTS: (id) => `/products/${id}/variants`,
  },
  INVENTORY: {
    LIST: '/inventory',
    STOCK_IN: '/inventory/stock-in',
    STOCK_OUT: '/inventory/stock-out',
    ADJUST: '/inventory/adjust',
    LOW_STOCK: '/inventory/low-stock',
    EXPIRING: '/inventory/expiring-soon',
    MOVEMENTS: '/inventory/movements',
  },
  SALES: {
    LIST: '/sales',
    CREATE: '/sales',
    DETAILS: (id) => `/sales/${id}`,
  },
  RETURNS: {
    LIST: '/returns',
    CREATE: '/returns',
    DETAILS: (id) => `/returns/${id}`,
  },
  INVOICES: {
    LIST: '/sales',
    CREATE: '/sales',
    DETAILS: (id) => `/sales/${id}`,
  },
  PURCHASES: {
    LIST: '/purchases',
    CREATE: '/purchases',
    DETAILS: (id) => `/purchases/${id}`,
  },
  CUSTOMERS: {
    LIST: '/customers',
    CREATE: '/customers',
    DETAILS: (id) => `/customers/${id}`,
  },
  DEBIT_CUSTOMERS: {
    LIST: '/debit-customers',
    RECORD_PAYMENT: (id) => `/debit-customers/${id}/payment`,
  },
  SUPPLIERS: {
    LIST: '/suppliers',
    CREATE: '/suppliers',
    DETAILS: (id) => `/suppliers/${id}`,
  },
  EMPLOYEES: {
    LIST: '/employees',
    CREATE: '/employees',
    DETAILS: (id) => `/employees/${id}`,
    UPDATE: (id) => `/employees/${id}`,
    DELETE: (id) => `/employees/${id}`,
  },
  FINANCE: {
    EXPENSES: '/expenses',
    PAYMENTS: '/payments',
  },
  REPORTS: {
    DASHBOARD_SUMMARY: '/reports/dashboard-summary',
    ANALYTICS_OVERVIEW: '/reports/analytics-overview',
    SALES_ANALYTICS: '/reports/sales-analytics',
    CATEGORY_PERFORMANCE: '/reports/category-performance',
    INVENTORY_VALUATION: '/reports/inventory-valuation',
  },
  UNITS: {
    LIST: '/units',
  },
};

export default API_ENDPOINTS;
