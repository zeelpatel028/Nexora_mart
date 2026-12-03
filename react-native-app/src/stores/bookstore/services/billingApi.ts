import apiClient from '../../../api/apiClient';
import { getStoreEndpoints } from '../../../api/endpoints';

const EP = getStoreEndpoints('bookstore');

export interface BillItemPayload {
  product_id: string;
  product_name?: string;
  quantity?: number;
  qty?: number;
  unit?: string;
  selling_price?: number;
  price_with_tax?: number;
  gst_rate?: number;
}

export interface MakeBillPayload {
  customer_id?: number | null;
  customer_type: 'WALK_IN' | 'KHATA' | 'walk_in' | 'khata';
  customer_name?: string;
  customer_phone?: string;
  walk_in_name?: string;
  walk_in_phone?: string;
  items: BillItemPayload[];
  discount_amount?: number;
  paid_amount?: number;
  payment_method?: string;
  idempotency_key?: string;
  template_id?: string;
  notes?: string;
}

export const billingApi = {
  makeBill: async (data: MakeBillPayload) => {
    const payload = {
      customer_type: String(data.customer_type || 'walk_in').toLowerCase(),
      customer_id: data.customer_id ?? null,
      walk_in_name: data.walk_in_name || data.customer_name || 'Walk-in Customer',
      walk_in_phone: data.walk_in_phone || data.customer_phone,
      discount_amount: Number(data.discount_amount ?? 0),
      paid_amount: data.paid_amount !== undefined ? Number(data.paid_amount) : undefined,
      payment_method: data.payment_method || 'CASH',
      idempotency_key: data.idempotency_key,
      template_id: data.template_id || 'modern_orange',
      items: (data.items || []).map((it) => ({
        product_id: String(it.product_id),
        product_name: it.product_name || 'Item',
        price_with_tax: Number(it.price_with_tax ?? it.selling_price ?? 0),
        gst_rate: Number(it.gst_rate ?? 0),
        unit: it.unit || 'Piece',
        qty: Number(it.qty ?? it.quantity ?? 1),
      })),
    };
    const res = await apiClient.post(EP.BILL.MAKE_BILL, payload);
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  listInvoices: async (params?: { customer_id?: number; search?: string; page?: number; limit?: number }) => {
    const res = await apiClient.get(EP.BILL.LIST, { params });
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },

  getInvoiceDetail: async (invoiceId: number) => {
    const res = await apiClient.get(EP.BILL.DETAIL(invoiceId));
    return res && (res as any).data !== undefined ? (res as any).data : res;
  },
};

export default billingApi;
