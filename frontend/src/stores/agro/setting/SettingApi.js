import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('agro');
export const agroSettingApi = api.setting;
export default agroSettingApi;
