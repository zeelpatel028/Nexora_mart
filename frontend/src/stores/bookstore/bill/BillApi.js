import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('bookstore');
export const bookstoreBillApi = api.bill;
export default bookstoreBillApi;
