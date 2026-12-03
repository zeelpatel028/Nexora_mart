import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('handloom');
export const handloomSupplierApi = api.supplier;
export default handloomSupplierApi;
