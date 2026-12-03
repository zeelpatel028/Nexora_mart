import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('clothing');
export const clothingCustomerApi = api.customer;
export default clothingCustomerApi;
