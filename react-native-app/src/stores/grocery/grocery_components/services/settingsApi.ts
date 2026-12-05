import apiClient from '../../../../api/apiClient';

export const settingsApi = {
  getShopSettings: async () => {
    return apiClient.get('/grocery/settings');
  },

  updateShopSettings: async (data: {
    theme?: string;
    language?: string;
    currency_code?: string;
    currency_symbol?: string;
    bill_template_id?: string;
    bill_sound_enabled?: boolean;
    bill_sound_id?: string;
  }) => {
    return apiClient.put('/grocery/settings', data);
  },

  exportBackup: async () => {
    return apiClient.get('/grocery/backup/export');
  },

  getBackupHistory: async () => {
    return apiClient.get('/grocery/backup/history');
  },

  restoreBackup: async (payload: any) => {
    return apiClient.post('/grocery/backup/restore', payload);
  },

  exportCsvBackup: async (params?: { start_date?: string; end_date?: string; sections?: string }) => {
    return apiClient.get('/grocery/backup/export-csv', { params });
  },

  restoreCsvBackup: async (payload: { files: Record<string, string>; skip_duplicates?: boolean }) => {
    return apiClient.post('/grocery/backup/restore-csv', payload);
  },

  getInvoiceTemplate: async () => {
    return apiClient.get('/settings/invoice-template');
  },

  updateInvoiceTemplate: async (payload: any) => {
    return apiClient.put('/settings/invoice-template', payload);
  },
};

export default settingsApi;
