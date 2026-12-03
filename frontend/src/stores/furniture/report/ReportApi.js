import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('furniture');
export const furnitureReportApi = api.report;
export default furnitureReportApi;
