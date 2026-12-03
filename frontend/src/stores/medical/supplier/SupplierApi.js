import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('medical');
export const medicalSupplierApi = api.supplier;
export default medicalSupplierApi;
