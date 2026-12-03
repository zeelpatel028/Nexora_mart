import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('grocery');
export const groceryReportApi = api.report;
export default groceryReportApi;
