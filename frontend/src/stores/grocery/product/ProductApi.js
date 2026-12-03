import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('grocery');
export const groceryProductApi = api.product;
export default groceryProductApi;
