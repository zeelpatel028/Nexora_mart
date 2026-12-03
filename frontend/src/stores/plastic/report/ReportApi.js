import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('plastic');
export const plasticReportApi = api.report;
export default plasticReportApi;
