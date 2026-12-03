import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('furniture');
export const furnitureSettingApi = api.setting;
export default furnitureSettingApi;
