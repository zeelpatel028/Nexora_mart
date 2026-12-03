import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('clothing');
export const clothingSupplierApi = api.supplier;
export default clothingSupplierApi;
