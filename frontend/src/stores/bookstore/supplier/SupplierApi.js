import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('bookstore');
export const bookstoreSupplierApi = api.supplier;
export default bookstoreSupplierApi;
