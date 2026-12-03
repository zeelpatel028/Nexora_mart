import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('grocery');
export const groceryCustomerApi = api.customer;
export default groceryCustomerApi;
