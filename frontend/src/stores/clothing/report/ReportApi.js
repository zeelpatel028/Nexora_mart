import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('clothing');
export const clothingReportApi = api.report;
export default clothingReportApi;
