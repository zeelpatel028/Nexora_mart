import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('bookstore');
export const bookstoreReportApi = api.report;
export default bookstoreReportApi;
