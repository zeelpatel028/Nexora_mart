import React from 'react';
import apiClient from '../../api/apiClient';
import StoreInfoView from './StoreInfoView';

const sharedStoreService = {
  getStoreInfo: () => apiClient.get<any>('/stores/info'),
  updateStoreInfo: (payload: any) => apiClient.put<any>('/stores/info', payload),
};

export const StoreInfoScreen: React.FC<any> = ({ route }) => {
  return (
    <StoreInfoView
      storeService={sharedStoreService}
      initialSection={route?.params?.section || null}
    />
  );
};

export default StoreInfoScreen;
