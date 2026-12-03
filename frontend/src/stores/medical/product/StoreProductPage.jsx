import React from 'react';
import { ProductCatalog } from '../../../components/products/ProductCatalog';
import { ProductForm } from '../../../components/products/ProductForm';

export const StoreProductPage = (props) => <ProductCatalog storeKey="medical" {...props} />;
export const StoreAddProductPage = (props) => <ProductForm storeKey="medical" {...props} />;
export default StoreProductPage;
