import { createStoreApi } from '../createStoreModule';
import { StoreHomePage } from './home';
import { StoreCustomerPage } from './customer';
import { StoreSupplierPage } from './supplier';
import { StoreProductPage, StoreAddProductPage } from './product';
import { StoreBillPage } from './bill';
import { StoreSettingPage } from './setting';
import { StoreReportPage } from './report';

export const storeKey = 'medical';
export const storeLabel = 'Medical / Pharmacy Store';
export const storeApi = createStoreApi('medical');

export {
  StoreHomePage,
  StoreCustomerPage,
  StoreSupplierPage,
  StoreProductPage,
  StoreAddProductPage,
  StoreBillPage,
  StoreSettingPage,
  StoreReportPage,
};

export default {
  storeKey,
  storeLabel,
  storeApi,
  HomePage: StoreHomePage,
  CustomerPage: StoreCustomerPage,
  SupplierPage: StoreSupplierPage,
  ProductPage: StoreProductPage,
  AddProductPage: StoreAddProductPage,
  BillPage: StoreBillPage,
  SettingPage: StoreSettingPage,
  ReportPage: StoreReportPage,
};
