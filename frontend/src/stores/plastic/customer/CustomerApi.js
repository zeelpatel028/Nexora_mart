import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('plastic');
export const plasticCustomerApi = api.customer;
export default plasticCustomerApi;
