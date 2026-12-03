import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('medical');
export const medicalCustomerApi = api.customer;
export default medicalCustomerApi;
