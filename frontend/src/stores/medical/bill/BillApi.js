import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('medical');
export const medicalBillApi = api.bill;
export default medicalBillApi;
