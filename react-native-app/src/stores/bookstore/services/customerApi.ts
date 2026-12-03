import apiClient from '../../../api/apiClient';
import { getStoreEndpoints } from '../../../api/endpoints';

const EP = getStoreEndpoints('bookstore');

export interface CustomerPayload {
  name: string;
  phone?: string;
  email?: string;
  address?: string;
  gst_number?: string;
  credit_limit?: number;
}

export const customerApi = {
  getDashboardMetrics: async () => {
    const res = await apiClient.get(EP.CUSTOMER.DASHBOARD);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  listCustomers: async (params?: { search?: string; page?: number; limit?: number }) => {
    const res = await apiClient.get(EP.CUSTOMER.LIST, { params });
    if (res && Array.isArray((res as any).items)) return (res as any).items;
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  createCustomer: async (data: CustomerPayload) => {
    const res = await apiClient.post(EP.CUSTOMER.CREATE, data);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  getCustomerDetails: async (customerId: number, _filterStatus: string = 'ALL') => {
    const res = await apiClient.get(EP.CUSTOMER.DETAIL(customerId));
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  receivePayment: async (customerId: number, data: { amount: number; payment_method?: string; notes?: string }) => {
    const res = await apiClient.post(EP.CUSTOMER.PAYMENT(customerId), data);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  getStatement: async (customerId: number) => {
    const res = await apiClient.get(EP.CUSTOMER.DETAIL(customerId));
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },
};

export default customerApi;
