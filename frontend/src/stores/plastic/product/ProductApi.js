import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('plastic');
export const plasticProductApi = api.product;
export default plasticProductApi;
