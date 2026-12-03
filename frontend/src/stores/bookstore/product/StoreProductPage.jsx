import React from 'react';
import { ProductCatalog } from '../../../components/products/ProductCatalog';
import { ProductForm } from '../../../components/products/ProductForm';

export const StoreProductPage = (props) => <ProductCatalog storeKey="bookstore" {...props} />;
export const StoreAddProductPage = (props) => <ProductForm storeKey="bookstore" {...props} />;
export default StoreProductPage;
