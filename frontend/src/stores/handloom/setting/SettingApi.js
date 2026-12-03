import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('handloom');
export const handloomSettingApi = api.setting;
export default handloomSettingApi;
