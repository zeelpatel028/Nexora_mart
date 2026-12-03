import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('agro');
export const agroSupplierApi = api.supplier;
export default agroSupplierApi;
