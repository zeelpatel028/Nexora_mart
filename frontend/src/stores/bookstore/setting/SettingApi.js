import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('bookstore');
export const bookstoreSettingApi = api.setting;
export default bookstoreSettingApi;
