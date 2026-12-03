import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('clothing');
export const clothingHomeApi = api.home;
export default clothingHomeApi;
