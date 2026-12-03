import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('handloom');
export const handloomCustomerApi = api.customer;
export default handloomCustomerApi;
