import apiClient from '../../../api/apiClient';
import { getStoreEndpoints } from '../../../api/endpoints';

const EP = getStoreEndpoints('bookstore');

export const settingsApi = {
  getShopSettings: async () => {
    const res = await apiClient.get(EP.SETTING.GET);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  updateShopSettings: async (data: any) => {
    const res = await apiClient.put(EP.SETTING.UPDATE, data);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  exportBackup: async () => {
    const res = await apiClient.get('/settings/backup');
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  restoreBackup: async (payload: any) => {
    const res = await apiClient.post('/settings/restore', payload);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  exportCsvBackup: async (params?: { start_date?: string; end_date?: string; sections?: string }) => {
    return apiClient.get('/settings/backup/export-csv', { params });
  },

  restoreCsvBackup: async (payload: { files: Record<string, string>; skip_duplicates?: boolean }) => {
    return apiClient.post('/settings/backup/restore-csv', payload);
  },

  getInvoiceTemplate: async () => {
    return apiClient.get('/settings/invoice-template');
  },

  updateInvoiceTemplate: async (payload: any) => {
    return apiClient.put('/settings/invoice-template', payload);
  },
};

export default settingsApi;
