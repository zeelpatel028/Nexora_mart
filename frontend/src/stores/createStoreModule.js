/**
 * Store-Wise API Factory for React Frontend.
 * Every store (`grocery`, `clothing`, `agro`, `plastic`, `handloom`, `furniture`, `bookstore`, `medical`)
 * uses its own isolated `/api/v1/<store>/<module>` endpoints via the centralized Axios client.
 */
import apiClient from '../api/client';
import { getStoreEndpoints } from '../api/endpoints';

export function createStoreApi(storeKey) {
  const ep = getStoreEndpoints(storeKey);

  return {
    storeKey,
    endpoints: ep,

    home: {
      getOverview: () => apiClient.get(ep.HOME.OVERVIEW),
    },

    customer: {
      previewId: () => apiClient.get(ep.CUSTOMER.PREVIEW_ID),
      getDashboard: () => apiClient.get(ep.CUSTOMER.DASHBOARD),
      list: (params = {}) => apiClient.get(ep.CUSTOMER.LIST, { params }),
      create: (payload) => apiClient.post(ep.CUSTOMER.CREATE, payload),
      getDetail: (id) => apiClient.get(ep.CUSTOMER.DETAIL(id)),
      update: (id, payload) => apiClient.put(ep.CUSTOMER.UPDATE(id), payload),
      remove: (id) => apiClient.delete(ep.CUSTOMER.DELETE(id)),
      recordPayment: (id, payload) => apiClient.post(ep.CUSTOMER.PAYMENT(id), payload),
    },

    supplier: {
      previewId: () => apiClient.get(ep.SUPPLIER.PREVIEW_ID),
      getDashboard: () => apiClient.get(ep.SUPPLIER.DASHBOARD),
      list: (params = {}) => apiClient.get(ep.SUPPLIER.LIST, { params }),
      create: (payload) => apiClient.post(ep.SUPPLIER.CREATE, payload),
      getDetail: (id) => apiClient.get(ep.SUPPLIER.DETAIL(id)),
      update: (id, payload) => apiClient.put(ep.SUPPLIER.UPDATE(id), payload),
      remove: (id) => apiClient.delete(ep.SUPPLIER.DELETE(id)),
      listOrders: (params = {}) => apiClient.get(ep.SUPPLIER.ORDERS_LIST, { params }),
      placeOrder: (payload) => apiClient.post(ep.SUPPLIER.ORDERS_CREATE, payload),
      receiveOrder: (id, payload) => apiClient.post(ep.SUPPLIER.ORDER_RECEIVE(id), payload),
      payOrder: (id, payload) => apiClient.post(ep.SUPPLIER.ORDER_PAY(id), payload),
    },

    product: {
      previewId: () => apiClient.get(ep.PRODUCT.PREVIEW_ID),
      getFormConfig: () => apiClient.get(ep.PRODUCT.FORM_CONFIG),
      list: (params = {}) => apiClient.get(ep.PRODUCT.LIST, { params }),
      create: (payload) => apiClient.post(ep.PRODUCT.CREATE, payload),
      getDetail: (id) => apiClient.get(ep.PRODUCT.DETAIL(id)),
      update: (id, payload) => apiClient.put(ep.PRODUCT.UPDATE(id), payload),
      adjustStock: (id, payload) => apiClient.post(ep.PRODUCT.STOCK(id), payload),
      getBatches: (id) => apiClient.get(ep.PRODUCT.BATCHES(id)),
      remove: (id) => apiClient.delete(ep.PRODUCT.DELETE(id)),
    },

    bill: {
      makeBill: (payload) => apiClient.post(ep.BILL.MAKE_BILL, payload),
      list: (params = {}) => apiClient.get(ep.BILL.LIST, { params }),
      getDetail: (id) => apiClient.get(ep.BILL.DETAIL(id)),
      remove: (id) => apiClient.delete(ep.BILL.DELETE(id)),
    },

    setting: {
      get: () => apiClient.get(ep.SETTING.GET),
      update: (payload) => apiClient.put(ep.SETTING.UPDATE, payload),
      getPrefixes: () => apiClient.get(ep.SETTING.PREFIXES),
      updatePrefixes: (prefixes) => apiClient.put(ep.SETTING.PREFIXES, { prefixes }),
    },

    report: {
      getSales: (params = {}) => apiClient.get(ep.REPORT.SALES, { params }),
      getInventoryValuation: () => apiClient.get(ep.REPORT.INVENTORY_VALUATION),
      getSummary: () => apiClient.get(ep.REPORT.SUMMARY),
    },
  };
}

export default createStoreApi;
