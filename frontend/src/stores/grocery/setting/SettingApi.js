import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('grocery');
export const grocerySettingApi = api.setting;
export default grocerySettingApi;
