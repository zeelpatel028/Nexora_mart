import React from 'react';
import billingApi from '../grocery_components/services/billingApi';
import InvoiceDetailView from '../../../components/invoice/InvoiceDetailView';

export const InvoiceScreen: React.FC = () => {
  return <InvoiceDetailView billingApi={billingApi} isGrocery />;
};

export default InvoiceScreen;
