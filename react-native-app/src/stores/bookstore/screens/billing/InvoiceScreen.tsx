import React from 'react';
import billingApi from '../../services/billingApi';
import InvoiceDetailView from '../../../../components/invoice/InvoiceDetailView';

export const InvoiceScreen: React.FC = () => {
  return <InvoiceDetailView billingApi={billingApi} isGrocery={false} />;
};

export default InvoiceScreen;
