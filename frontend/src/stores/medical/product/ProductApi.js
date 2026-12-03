import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('medical');
export const medicalProductApi = api.product;
export default medicalProductApi;
