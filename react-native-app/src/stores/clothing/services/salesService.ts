/**
 * Sales, Orders & POS Billing Service
 */
import apiClient from '../../../api/apiClient';
import Endpoints from '../../../api/endpoints';
import billingApi, { normalizeInvoice } from './billingApi';
import { Sale, SaleCreatePayload, SalesReturn, ReturnCreatePayload } from '../../../api/types';

export const salesService = {
  async getSales(params?: {
    date?: string;
    startDate?: string;
    endDate?: string;
    start_date?: string;
    end_date?: string;
    search?: string;
    customerId?: number;
    paymentStatus?: string;
    paymentMethod?: string;
    page?: number;
    limit?: number;
  }): Promise<Sale[]> {
    const res = await billingApi.listInvoices({
      customer_id: params?.customerId,
      payment_status: params?.paymentStatus,
      search: params?.search,
      date: params?.date,
      start_date: params?.start_date || params?.startDate,
      end_date: params?.end_date || params?.endDate,
      page: params?.page || 1,
      limit: params?.limit || 50,
    });
    const items = Array.isArray(res) ? res : (res as any)?.items || [];
    if (items.length > 0) return items as Sale[];
    return apiClient
      .get<Sale[]>(Endpoints.SALES.LIST, {
        params: {
          date: params?.date,
          start_date: params?.start_date || params?.startDate,
          end_date: params?.end_date || params?.endDate,
          search: params?.search,
          customer_id: params?.customerId,
          payment_status: params?.paymentStatus,
          payment_method: params?.paymentMethod,
          page: params?.page || 1,
          limit: params?.limit || 50,
        },
      })
      .catch(() => [] as Sale[]);
  },

  async getSaleDetail(id: string | number): Promise<Sale> {
    try {
      return (await billingApi.getInvoiceDetail(id)) as Sale;
    } catch {
      return apiClient.get<Sale>(Endpoints.SALES.DETAIL(Number(id)));
    }
  },

  async createSale(payload: SaleCreatePayload | any): Promise<Sale> {
    const res = await billingApi.makeBill({
      customer_type: payload.customer_id ? 'khata' : 'walk_in',
      customer_id: payload.customer_id,
      walk_in_name: payload.customer_name || 'Walk-in Customer',
      walk_in_phone: payload.customer_phone,
      payment_method: payload.payment_method || 'CASH',
      paid_amount: payload.paid_amount,
      discount_amount: payload.discount_amount,
      items: (payload.items || []).map((it: any) => ({
        product_id: String(it.product_id),
        product_name: it.product_name || 'Item',
        price_with_tax: Number(it.unit_price ?? it.selling_price ?? it.price_with_tax ?? 0),
        gst_rate: Number(it.gst_rate ?? 0),
        unit: it.unit || 'Piece',
        qty: Number(it.quantity ?? it.qty ?? 1),
      })),
    });
    return normalizeInvoice(res) as Sale;
  },

  async processReturn(payload: ReturnCreatePayload): Promise<SalesReturn> {
    return apiClient.post<SalesReturn>(Endpoints.RETURNS.CREATE, payload);
  },

  async getReturns(params?: { page?: number; limit?: number }): Promise<{ items: SalesReturn[]; total: number }> {
    return apiClient.get<{ items: SalesReturn[]; total: number }>(Endpoints.RETURNS.LIST, {
      params: {
        page: params?.page || 1,
        limit: params?.limit || 50,
      },
    });
  },
};

export default salesService;
