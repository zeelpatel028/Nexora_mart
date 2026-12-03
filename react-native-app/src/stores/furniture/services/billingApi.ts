import apiClient from '../../../api/apiClient';
import { getStoreEndpoints } from '../../../api/endpoints';

const EP = getStoreEndpoints('furniture');

export interface BillItemPayload {
  product_id: string | number;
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
  customer_address?: string;
  walk_in_name?: string;
  walk_in_phone?: string;
  walk_in_address?: string;
  items: BillItemPayload[];
  discount_amount?: number;
  paid_amount?: number;
  payment_method?: string;
  idempotency_key?: string;
  template_id?: string;
  notes?: string;
}

export function normalizeInvoice(raw: any) {
  const inv = raw && raw.invoice ? raw.invoice : raw;
  if (!inv) return inv;
  const grandTotal = Number(inv.grand_total ?? inv.total_amount ?? 0);
  const paidAmount =
    inv.paid_amount !== undefined && inv.paid_amount !== null
      ? Number(inv.paid_amount)
      : String(inv.payment_status || '').toLowerCase() === 'paid'
      ? grandTotal
      : 0;
  const remaining = Number(
    inv.remaining_amount ?? inv.due_amount ?? inv.balance_amount ?? Math.max(0, grandTotal - paidAmount)
  );

  return {
    ...inv,
    invoice_code: inv.invoice_code || inv.invoice_number,
    invoice_number: inv.invoice_number || inv.invoice_code,
    customer_name: inv.customer_name || inv.walk_in_name || 'Walk-in Customer',
    customer_phone: inv.customer_phone || inv.walk_in_phone || null,
    customer_address: inv.customer_address || inv.walk_in_address || null,
    subtotal: Number(inv.subtotal ?? 0),
    total_tax: Number(inv.total_tax ?? inv.tax_amount ?? 0),
    tax_amount: Number(inv.tax_amount ?? inv.total_tax ?? 0),
    discount_amount: Number(inv.discount_amount ?? 0),
    grand_total: grandTotal,
    total_amount: grandTotal,
    paid_amount: paidAmount,
    due_amount: remaining,
    remaining_amount: remaining,
    balance_amount: remaining,
    payment_status: String(inv.payment_status || 'unpaid').toLowerCase(),
    items: (inv.items || []).map((it: any) => {
      const qty = Number(it.qty ?? it.quantity ?? 0);
      const unitPrice = Number(it.price_with_tax ?? it.unit_price ?? 0);
      const lineTotal = Number(it.line_total ?? it.total_amount ?? it.total_price ?? qty * unitPrice);
      return {
        ...it,
        qty,
        quantity: qty,
        base_price: Number(it.base_price ?? 0),
        gst_rate: Number(it.gst_rate ?? 0),
        tax_amount: Number(it.tax_amount ?? 0),
        price_with_tax: unitPrice,
        unit_price: unitPrice,
        line_total: lineTotal,
        total_amount: lineTotal,
        total_price: lineTotal,
        subtotal: Number(it.subtotal ?? lineTotal),
      };
    }),
  };
}

export const billingApi = {
  makeBill: async (data: MakeBillPayload) => {
    const payload = {
      customer_type: String(data.customer_type || 'walk_in').toLowerCase(),
      customer_id: data.customer_id ?? null,
      walk_in_name: data.walk_in_name || data.customer_name || 'Walk-in Customer',
      walk_in_phone: data.walk_in_phone || data.customer_phone,
      walk_in_address: data.walk_in_address || data.customer_address,
      discount_amount: Number(data.discount_amount ?? 0),
      paid_amount: data.paid_amount !== undefined ? Number(data.paid_amount) : undefined,
      payment_method: data.payment_method || 'CASH',
      idempotency_key:
        data.idempotency_key || `bill-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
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
    const body = res && (res as any).data !== undefined ? (res as any).data : res;
    return normalizeInvoice(body);
  },

  listInvoices: async (params?: {
    customer_id?: number;
    payment_status?: string;
    search?: string;
    date?: string;
    start_date?: string;
    end_date?: string;
    page?: number;
    limit?: number;
  }) => {
    const res = await apiClient.get(EP.BILL.LIST, { params });
    const body = res && (res as any).data !== undefined ? (res as any).data : res;
    if (Array.isArray(body)) {
      return body.map(normalizeInvoice);
    }
    const items = Array.isArray((body as any)?.items) ? (body as any).items.map(normalizeInvoice) : [];
    return { ...(body as any), items };
  },

  getInvoiceDetail: async (invoiceId: string | number) => {
    const res = await apiClient.get(EP.BILL.DETAIL(invoiceId));
    const body = res && (res as any).data !== undefined ? (res as any).data : res;
    return normalizeInvoice(body);
  },

  getInvoicePdfUrl: (invoiceId: string | number) => EP.BILL.PDF(invoiceId),
};

export default billingApi;
