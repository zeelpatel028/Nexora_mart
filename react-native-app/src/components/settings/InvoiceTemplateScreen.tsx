import React from 'react';
import apiClient from '../../api/apiClient';
import InvoiceTemplateView from './InvoiceTemplateView';

const sharedStoreService = {
  getStoreInfo: () => apiClient.get<any>('/stores/info'),
};

export const InvoiceTemplateScreen: React.FC = () => {
  return <InvoiceTemplateView storeService={sharedStoreService} />;
};

export default InvoiceTemplateScreen;
