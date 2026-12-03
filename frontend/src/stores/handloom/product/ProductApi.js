import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('handloom');
export const handloomProductApi = api.product;
export default handloomProductApi;
