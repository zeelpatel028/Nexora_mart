import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('agro');
export const agroCustomerApi = api.customer;
export default agroCustomerApi;
