import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('furniture');
export const furnitureProductApi = api.product;
export default furnitureProductApi;
