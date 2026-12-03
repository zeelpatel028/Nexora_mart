/**
 * Store Profile & Settings Service
 */
import apiClient from '../../../../api/apiClient';
import Endpoints from '../../../../api/endpoints';
import { Store, StoreUpdatePayload } from '../../../../api/types';

export const storeService = {
  async getMyStore(): Promise<Store> {
    return apiClient.get<Store>(Endpoints.STORES.MY_STORE);
  },

  async updateMyStore(payload: StoreUpdatePayload): Promise<Store> {
    return apiClient.put<Store>(Endpoints.STORES.MY_STORE, payload);
  },

  async getStoreAccountDetails(): Promise<any> {
    return apiClient.get<any>('/stores/account-details');
  },

  async updateStoreAccountDetails(payload: any): Promise<any> {
    return apiClient.put<any>('/stores/account-details', payload);
  },

  async getStoreInfo(): Promise<any> {
    return apiClient.get<any>('/stores/info');
  },

  async updateStoreInfo(payload: any): Promise<any> {
    return apiClient.put<any>('/stores/info', payload);
  },
};

export default storeService;

