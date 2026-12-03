import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('medical');
export const medicalReportApi = api.report;
export default medicalReportApi;
