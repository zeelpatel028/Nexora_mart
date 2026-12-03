import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('furniture');
export const furnitureCustomerApi = api.customer;
export default furnitureCustomerApi;
