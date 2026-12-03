import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('clothing');
export const clothingProductApi = api.product;
export default clothingProductApi;
