import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('agro');
export const agroReportApi = api.report;
export default agroReportApi;
