import React from 'react';
import { PosBillingView } from '../../../components/billing/PosBillingView';
import { billingApi } from '../grocery_components/services/billingApi';
import { customerApi } from '../grocery_components/services/customerApi';
import { productService } from '../grocery_components/services';

export const PosBillingScreen: React.FC = () => (
  <PosBillingView
    productService={productService}
    customerApi={customerApi}
    billingApi={billingApi}
    isGrocery={true}
  />
);

export default PosBillingScreen;
