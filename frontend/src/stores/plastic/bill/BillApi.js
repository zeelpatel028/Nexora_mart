import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('plastic');
export const plasticBillApi = api.bill;
export default plasticBillApi;
