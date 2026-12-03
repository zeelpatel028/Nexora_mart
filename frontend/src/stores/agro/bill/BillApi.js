import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('agro');
export const agroBillApi = api.bill;
export default agroBillApi;
