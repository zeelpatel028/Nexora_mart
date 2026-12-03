import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('bookstore');
export const bookstoreCustomerApi = api.customer;
export default bookstoreCustomerApi;
