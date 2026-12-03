import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('furniture');
export const furnitureSupplierApi = api.supplier;
export default furnitureSupplierApi;
