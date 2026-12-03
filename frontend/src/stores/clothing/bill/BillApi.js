import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('clothing');
export const clothingBillApi = api.bill;
export default clothingBillApi;
