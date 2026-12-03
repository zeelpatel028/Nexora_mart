import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('handloom');
export const handloomReportApi = api.report;
export default handloomReportApi;
