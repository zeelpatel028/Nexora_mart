import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('agro');
export const agroHomeApi = api.home;
export default agroHomeApi;
