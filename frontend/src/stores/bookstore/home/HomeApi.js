import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('bookstore');
export const bookstoreHomeApi = api.home;
export default bookstoreHomeApi;
