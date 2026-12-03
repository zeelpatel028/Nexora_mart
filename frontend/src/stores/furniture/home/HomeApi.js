import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('furniture');
export const furnitureHomeApi = api.home;
export default furnitureHomeApi;
