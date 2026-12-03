import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('clothing');
export const clothingSettingApi = api.setting;
export default clothingSettingApi;
