import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('medical');
export const medicalHomeApi = api.home;
export default medicalHomeApi;
