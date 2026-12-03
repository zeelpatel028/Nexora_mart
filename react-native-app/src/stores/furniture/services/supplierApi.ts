import apiClient from '../../../api/apiClient';
import { getStoreEndpoints } from '../../../api/endpoints';

const EP = getStoreEndpoints('furniture');

export interface SupplierPayload {
  name: string;
  company_name?: string;
  store_name?: string;
  seller_name?: string;
  phone?: string;
  email?: string;
  address?: string;
  gst_number?: string;
  bank_account_number?: string;
  bank_ifsc?: string;
  bank_name?: string;
}

export const supplierApi = {
  getDashboardMetrics: async () => {
    const res = await apiClient.get(EP.SUPPLIER.DASHBOARD);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  listSuppliers: async (params?: { search?: string; page?: number; limit?: number }) => {
    const res = await apiClient.get(EP.SUPPLIER.LIST, { params });
    if (res && Array.isArray((res as any).items)) return (res as any).items;
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  createSupplier: async (data: SupplierPayload) => {
    const res = await apiClient.post(EP.SUPPLIER.CREATE, data);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  getSupplierDetails: async (supplierId: number) => {
    const res = await apiClient.get(EP.SUPPLIER.DETAIL(supplierId));
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  paySupplier: async (supplierId: number, data: { amount: number; payment_method?: string; notes?: string }) => {
    const res = await apiClient.post(EP.SUPPLIER.ORDER_PAY(supplierId), data);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  getStatement: async (supplierId: number) => {
    const res = await apiClient.get(EP.SUPPLIER.DETAIL(supplierId));
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },
};

export default supplierApi;
