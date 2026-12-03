import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('handloom');
export const handloomBillApi = api.bill;
export default handloomBillApi;
