import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('medical');
export const medicalSettingApi = api.setting;
export default medicalSettingApi;
