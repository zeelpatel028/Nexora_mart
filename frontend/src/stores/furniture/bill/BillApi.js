import { createStoreApi } from '../../createStoreModule';
const api = createStoreApi('furniture');
export const furnitureBillApi = api.bill;
export default furnitureBillApi;
