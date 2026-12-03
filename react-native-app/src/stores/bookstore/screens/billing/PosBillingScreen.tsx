import React from 'react';
import { PosBillingView } from '../../../../components/billing/PosBillingView';
import { billingApi } from '../../services/billingApi';
import { customerApi } from '../../services/customerApi';
import { productService } from '../../services';

export const PosBillingScreen: React.FC = () => (
  <PosBillingView
    productService={productService}
    customerApi={customerApi}
    billingApi={billingApi}
    isGrocery={false}
  />
);

export default PosBillingScreen;
