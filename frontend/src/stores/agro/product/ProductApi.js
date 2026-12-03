import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('agro');
export const agroProductApi = api.product;
export default agroProductApi;
