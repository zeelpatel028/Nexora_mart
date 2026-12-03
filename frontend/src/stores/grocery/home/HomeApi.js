import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('grocery');
export const groceryHomeApi = api.home;
export default groceryHomeApi;
