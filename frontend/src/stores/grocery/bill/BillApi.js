import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('grocery');
export const groceryBillApi = api.bill;
export default groceryBillApi;
