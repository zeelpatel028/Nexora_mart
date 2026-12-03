import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('grocery');
export const grocerySupplierApi = api.supplier;
export default grocerySupplierApi;
