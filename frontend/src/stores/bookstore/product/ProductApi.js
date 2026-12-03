import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('bookstore');
export const bookstoreProductApi = api.product;
export default bookstoreProductApi;
