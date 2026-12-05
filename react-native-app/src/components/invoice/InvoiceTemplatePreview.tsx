import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { InvoicePreferences } from '../../navigation/context/SettingsContext';

export interface InvoicePreviewData {
  invoice_number: string;
  created_at?: string;
  payment_method?: string;
  payment_status?: string;
  customer_name?: string;
  customer_phone?: string;
  customer_balance?: number;
  subtotal?: number;
  tax_amount?: number;
  discount_amount?: number;
  total_amount?: number;
  paid_amount?: number;
  due_amount?: number;
  notes?: string;
  template_id?: string;
  store_name?: string;
  store_address?: string;
  store_phone?: string;
  store_email?: string;
  owner_name?: string;
  owner_phone?: string;
  store_gst?: string;
  store_pan?: string;
  bank_details?: {
    account_holder_name?: string;
    bank_name?: string;
    account_number?: string;
    ifsc_code?: string;
    branch_name?: string;
    upi_id?: string;
  };
  items?: Array<{
    product_name?: string;
    name?: string;
    quantity?: number;
    qty?: number;
    unit?: string;
    selling_price?: number;
    unit_price?: number;
    price?: number;
    gst_rate?: number;
    tax_amount?: number;
    total?: number;
    line_total?: number;
  }>;
  invoice_preferences?: Partial<InvoicePreferences>;
}

export const INVOICE_COLOR_PALETTE = [
  { hex: '#F57C00', tint: '#FFF3E0', label: 'Tulsi Orange' },
  { hex: '#1E293B', tint: '#F8FAFC', label: 'Slate Ink' },
  { hex: '#0F766E', tint: '#F0FDFA', label: 'Emerald' },
  { hex: '#2563EB', tint: '#EFF6FF', label: 'Royal Blue' },
  { hex: '#7C3AED', tint: '#F5F3FF', label: 'Violet' },
  { hex: '#DC2626', tint: '#FEF2F2', label: 'Crimson' },
] as const;

export const INVOICE_TEMPLATE_META = [
  {
    id: 'modern_orange',
    name: 'Modern Orange',
    subtitle: 'Signature Tulsi Mart accent header & structured GST summary',
    accent: '#F57C00',
    tint: '#FFF3E0',
    badge: 'Recommended',
  },
  {
    id: 'classic_clean',
    name: 'Classic Clean',
    subtitle: 'Traditional boxed tax invoice with crisp bordered grid',
    accent: '#1E293B',
    tint: '#F8FAFC',
    badge: 'GST Standard',
  },
  {
    id: 'thermal_compact',
    name: 'Thermal Compact',
    subtitle: 'POS receipt-inspired layout built for fast counter billing',
    accent: '#334155',
    tint: '#F1F5F9',
    badge: '80mm POS Style',
  },
  {
    id: 'minimal_gst',
    name: 'Minimal GST',
    subtitle: 'Spacious clean header with itemized GST breakdown',
    accent: '#0F766E',
    tint: '#F0FDFA',
    badge: 'Minimal',
  },
  {
    id: 'executive_striped',
    name: 'Executive Banner',
    subtitle: 'Full-width bold color header banner with dual metadata blocks',
    accent: '#2563EB',
    tint: '#EFF6FF',
    badge: 'Executive',
  },
  {
    id: 'royal_boxed',
    name: 'Royal Boxed',
    subtitle: 'Bordered header banner & double-framed tax invoice grid',
    accent: '#7C3AED',
    tint: '#F5F3FF',
    badge: 'Premium',
  },
] as const;

interface Props {
  data: InvoicePreviewData;
  preferences?: Partial<InvoicePreferences>;
  currencySymbol?: string;
}

const cleanNoteText = (raw?: string): string => {
  if (!raw) return '';
  return raw.replace(/\[TPL:[^\]]+\]\s*/g, '').trim();
};

const fmtMoney = (val: any, sym = '₹'): string =>
  `${sym}${Number(val || 0).toFixed(2)}`;

export const InvoiceTemplatePreview: React.FC<Props> = ({
  data,
  preferences,
  currencySymbol = '₹',
}) => {
  const tplId = data.template_id || preferences?.template_id || 'modern_orange';
  const defaultMetaAccent =
    INVOICE_TEMPLATE_META.find((t) => t.id === tplId)?.accent || '#F57C00';
  const resolvedColor =
    data.invoice_preferences?.accent_color ||
    preferences?.accent_color ||
    defaultMetaAccent;
  const prefs: InvoicePreferences = {
    template_id: tplId,
    accent_color: resolvedColor,
    show_store_address:
      data.invoice_preferences?.show_store_address ?? preferences?.show_store_address ?? true,
    show_owner_contact:
      data.invoice_preferences?.show_owner_contact ?? preferences?.show_owner_contact ?? true,
    show_gst: data.invoice_preferences?.show_gst ?? preferences?.show_gst ?? true,
    show_bank_details:
      data.invoice_preferences?.show_bank_details ?? preferences?.show_bank_details ?? false,
    show_khata_balance:
      data.invoice_preferences?.show_khata_balance ?? preferences?.show_khata_balance ?? true,
    footer_note:
      data.invoice_preferences?.footer_note ??
      preferences?.footer_note ??
      'Thank you for shopping with us!',
  };

  const isModern = tplId === 'modern_orange';
  const isClassic = tplId === 'classic_clean' || tplId === 'royal_boxed';
  const isThermal = tplId === 'thermal_compact';
  const isMinimal = tplId === 'minimal_gst' || tplId === 'executive_striped';

  const accent = resolvedColor;
  const paletteMatch = INVOICE_COLOR_PALETTE.find(
    (c) => c.hex.toUpperCase() === String(accent).toUpperCase(),
  );
  const headerBg = isThermal
    ? '#FFFFFF'
    : paletteMatch?.tint || (isModern ? '#FFF7ED' : isMinimal ? '#F0FDFA' : '#F8FAFC');
  const isKhata =
    String(data.payment_method || '').toUpperCase() === 'KHATA' ||
    String(data.payment_status || '').toUpperCase() === 'UNPAID' ||
    String(data.payment_status || '').toUpperCase() === 'CREDIT' ||
    Number(data.due_amount || 0) > 0;

  const statusText = String(data.payment_status || (isKhata ? 'UNPAID' : 'PAID')).toUpperCase();
  const statusColor = isKhata ? '#DC2626' : '#15803D';
  const statusBg = isKhata ? '#FEE2E2' : '#DCFCE7';

  const items = data.items || [];
  const bank = data.bank_details || {};
  const hasBankInfo = Boolean(
    bank.bank_name || bank.account_number || bank.ifsc_code || bank.upi_id,
  );
  const storeNameDisplay = (data.store_name || '').trim() || 'Store Invoice';
  const noteText = cleanNoteText(data.notes);
  const dateDisplay = data.created_at
    ? new Date(data.created_at).toLocaleString('en-IN', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })
    : new Date().toLocaleDateString('en-IN');

  return (
    <View
      style={[
        styles.sheet,
        isClassic && styles.classicSheet,
        isThermal && styles.thermalSheet,
      ]}
    >
      {/* Top Accent Bar for Modern / Minimal */}
      {(isModern || isMinimal) && <View style={[styles.topBar, { backgroundColor: accent }]} />}

      {/* Header */}
      <View
        style={[
          styles.headerBox,
          { backgroundColor: isThermal ? '#FFFFFF' : headerBg },
          isThermal && styles.thermalHeader,
        ]}
      >
        <View style={isThermal ? styles.thermalCenter : styles.headerLeft}>
          <Text style={[styles.storeTitle, isThermal && styles.monoCenter, { color: accent }]}>
            {storeNameDisplay}
          </Text>
          {prefs.show_store_address && !!data.store_address?.trim() && (
            <Text style={[styles.metaLine, isThermal && styles.monoCenter]}>
              {data.store_address.trim()}
            </Text>
          )}
          {prefs.show_owner_contact &&
            Boolean(data.owner_name?.trim() || data.owner_phone?.trim() || data.store_phone?.trim()) && (
              <Text style={[styles.metaLine, isThermal && styles.monoCenter]}>
                {[
                  data.owner_name?.trim() ? `Owner: ${data.owner_name.trim()}` : '',
                  data.store_phone?.trim() || data.owner_phone?.trim()
                    ? `Ph: ${data.store_phone?.trim() || data.owner_phone?.trim()}`
                    : '',
                ]
                  .filter(Boolean)
                  .join('  |  ')}
              </Text>
            )}
          {prefs.show_gst && (!!data.store_gst?.trim() || !!data.store_pan?.trim()) && (
            <Text style={[styles.metaLine, isThermal && styles.monoCenter]}>
              {[
                data.store_gst?.trim() ? `GSTIN: ${data.store_gst.trim()}` : '',
                data.store_pan?.trim() ? `PAN: ${data.store_pan.trim()}` : '',
              ]
                .filter(Boolean)
                .join('  |  ')}
            </Text>
          )}
        </View>

        {!isThermal && (
          <View style={styles.headerRight}>
            <Text style={[styles.invoiceWord, { color: accent }]}>TAX INVOICE</Text>
            <View style={[styles.statusPill, { backgroundColor: statusBg }]}>
              <Text style={[styles.statusText, { color: statusColor }]}>{statusText}</Text>
            </View>
          </View>
        )}
      </View>

      {isThermal && <Text style={styles.dashedDivider}>- - - - - - - - - - - - - - - - - - -</Text>}

      {/* Invoice & Customer Info */}
      <View style={styles.metaGrid}>
        <View style={styles.metaCol}>
          <Text style={styles.sectionLabel}>BILLED TO</Text>
          <Text style={styles.customerName}>{data.customer_name || 'Walk-in Customer'}</Text>
          {!!data.customer_phone?.trim() && (
            <Text style={styles.metaLine}>Phone: {data.customer_phone.trim()}</Text>
          )}
        </View>
        <View style={[styles.metaCol, { alignItems: 'flex-end' }]}>
          <Text style={styles.sectionLabel}>INVOICE DETAILS</Text>
          <Text style={styles.invNo}>{data.invoice_number || 'INV-PREVIEW'}</Text>
          <Text style={styles.metaLine}>{dateDisplay}</Text>
          <Text style={styles.metaLine}>
            Method: {String(data.payment_method || 'CASH').toUpperCase()}
          </Text>
        </View>
      </View>

      {/* Item Table */}
      <View style={[styles.tableHeader, { backgroundColor: isClassic ? '#1E293B' : accent }]}>
        <Text style={[styles.th, { flex: 2.2 }]}>ITEM</Text>
        <Text style={[styles.th, { flex: 0.7, textAlign: 'center' }]}>QTY</Text>
        <Text style={[styles.th, { flex: 1, textAlign: 'right' }]}>RATE</Text>
        <Text style={[styles.th, { flex: 1.1, textAlign: 'right' }]}>AMOUNT</Text>
      </View>

      {items.map((item, idx) => {
        const qty = Number(item.quantity ?? item.qty ?? 1);
        const rate = Number(item.selling_price ?? item.unit_price ?? item.price ?? 0);
        const gst = Number(item.gst_rate ?? 0);
        const lineTotal = Number(item.total ?? item.line_total ?? qty * rate);
        return (
          <View
            key={`${idx}_${item.product_name || item.name}`}
            style={[
              styles.tableRow,
              idx % 2 === 1 && !isThermal && styles.tableRowAlt,
            ]}
          >
            <View style={{ flex: 2.2, paddingRight: 6 }}>
              <Text style={styles.tdName}>{item.product_name || item.name || 'Item'}</Text>
              {gst > 0 && <Text style={styles.tdSub}>GST {gst}%</Text>}
            </View>
            <Text style={[styles.td, { flex: 0.7, textAlign: 'center' }]}>
              {qty}
              {item.unit ? ` ${item.unit}` : ''}
            </Text>
            <Text style={[styles.td, { flex: 1, textAlign: 'right' }]}>
              {fmtMoney(rate, currencySymbol)}
            </Text>
            <Text style={[styles.tdBold, { flex: 1.1, textAlign: 'right' }]}>
              {fmtMoney(lineTotal, currencySymbol)}
            </Text>
          </View>
        );
      })}

      {/* Totals */}
      <View style={styles.totalsContainer}>
        <View style={styles.totalRow}>
          <Text style={styles.totalLabel}>Subtotal</Text>
          <Text style={styles.totalVal}>{fmtMoney(data.subtotal, currencySymbol)}</Text>
        </View>
        {Number(data.tax_amount || 0) > 0 && (
          <View style={styles.totalRow}>
            <Text style={styles.totalLabel}>Tax (GST)</Text>
            <Text style={styles.totalVal}>{fmtMoney(data.tax_amount, currencySymbol)}</Text>
          </View>
        )}
        {Number(data.discount_amount || 0) > 0 && (
          <View style={styles.totalRow}>
            <Text style={styles.totalLabel}>Discount</Text>
            <Text style={[styles.totalVal, { color: '#16A34A' }]}>
              -{fmtMoney(data.discount_amount, currencySymbol)}
            </Text>
          </View>
        )}
        <View style={[styles.grandRow, { borderTopColor: accent }]}>
          <Text style={[styles.grandLabel, { color: accent }]}>Total Amount</Text>
          <Text style={[styles.grandVal, { color: accent }]}>
            {fmtMoney(data.total_amount, currencySymbol)}
          </Text>
        </View>

        <View style={styles.totalRow}>
          <Text style={styles.totalLabel}>Paid Amount</Text>
          <Text style={[styles.totalVal, { color: '#15803D', fontWeight: '700' }]}>
            {fmtMoney(data.paid_amount, currencySymbol)}
          </Text>
        </View>
        {Number(data.due_amount || 0) > 0 && (
          <View style={styles.totalRow}>
            <Text style={[styles.totalLabel, { color: '#DC2626', fontWeight: '700' }]}>
              Bill Due / Credit
            </Text>
            <Text style={[styles.totalVal, { color: '#DC2626', fontWeight: '700' }]}>
              {fmtMoney(data.due_amount, currencySymbol)}
            </Text>
          </View>
        )}
      </View>

      {/* Khata Outstanding Box */}
      {prefs.show_khata_balance &&
        (isKhata || Number(data.customer_balance || 0) > 0) &&
        Number(data.customer_balance ?? data.due_amount ?? 0) > 0 && (
          <View style={styles.khataBox}>
            <Text style={styles.khataLabel}>Customer Khata Outstanding Balance</Text>
            <Text style={styles.khataAmount}>
              {fmtMoney(data.customer_balance ?? data.due_amount, currencySymbol)}
            </Text>
          </View>
        )}

      {/* Bank / UPI Details if enabled and present */}
      {prefs.show_bank_details && hasBankInfo && (
        <View style={styles.bankBox}>
          <Text style={styles.sectionLabel}>BANK / PAYMENT DETAILS</Text>
          {!!bank.account_holder_name && (
            <Text style={styles.metaLine}>A/c Holder: {bank.account_holder_name}</Text>
          )}
          {(!!bank.bank_name || !!bank.branch_name) && (
            <Text style={styles.metaLine}>
              Bank: {[bank.bank_name, bank.branch_name].filter(Boolean).join(', ')}
            </Text>
          )}
          {!!bank.account_number && (
            <Text style={styles.metaLine}>A/c No: {bank.account_number}</Text>
          )}
          {!!bank.ifsc_code && <Text style={styles.metaLine}>IFSC: {bank.ifsc_code}</Text>}
          {!!bank.upi_id && <Text style={styles.metaLine}>UPI ID: {bank.upi_id}</Text>}
        </View>
      )}

      {!!noteText && (
        <View style={styles.notesBox}>
          <Text style={styles.sectionLabel}>NOTES</Text>
          <Text style={styles.metaLine}>{noteText}</Text>
        </View>
      )}

      {/* Footer */}
      {!!prefs.footer_note?.trim() && (
        <Text style={[styles.footerText, { color: accent }]}>{prefs.footer_note.trim()}</Text>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  sheet: {
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    borderWidth: 1,
    borderColor: '#E2E8F0',
    overflow: 'hidden',
    elevation: 2,
    shadowColor: '#0F172A',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
  },
  classicSheet: {
    borderRadius: 4,
    borderWidth: 1.5,
    borderColor: '#1E293B',
  },
  thermalSheet: {
    borderRadius: 8,
    borderStyle: 'dashed',
    borderColor: '#64748B',
  },
  topBar: {
    height: 6,
    width: '100%',
  },
  headerBox: {
    padding: 16,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    borderBottomWidth: 1,
    borderBottomColor: '#E2E8F0',
  },
  thermalHeader: {
    flexDirection: 'column',
    alignItems: 'center',
    borderBottomWidth: 0,
    paddingBottom: 6,
  },
  thermalCenter: {
    alignItems: 'center',
    width: '100%',
  },
  headerLeft: {
    flex: 1,
    paddingRight: 10,
  },
  headerRight: {
    alignItems: 'flex-end',
  },
  storeTitle: {
    fontSize: 18,
    fontWeight: '800',
    marginBottom: 4,
  },
  monoCenter: {
    textAlign: 'center',
  },
  metaLine: {
    fontSize: 12,
    color: '#475569',
    lineHeight: 17,
  },
  invoiceWord: {
    fontSize: 13,
    fontWeight: '800',
    letterSpacing: 0.6,
    marginBottom: 6,
  },
  statusPill: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  statusText: {
    fontSize: 11,
    fontWeight: '800',
  },
  dashedDivider: {
    textAlign: 'center',
    color: '#94A3B8',
    fontSize: 12,
    marginBottom: 6,
  },
  metaGrid: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F1F5F9',
  },
  metaCol: {
    flex: 1,
  },
  sectionLabel: {
    fontSize: 10,
    fontWeight: '700',
    color: '#94A3B8',
    letterSpacing: 0.8,
    marginBottom: 4,
  },
  customerName: {
    fontSize: 14,
    fontWeight: '700',
    color: '#0F172A',
  },
  invNo: {
    fontSize: 13,
    fontWeight: '700',
    color: '#0F172A',
  },
  tableHeader: {
    flexDirection: 'row',
    paddingHorizontal: 16,
    paddingVertical: 9,
  },
  th: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 0.4,
  },
  tableRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderBottomWidth: 1,
    borderBottomColor: '#F1F5F9',
  },
  tableRowAlt: {
    backgroundColor: '#F8FAFC',
  },
  tdName: {
    fontSize: 13,
    fontWeight: '600',
    color: '#0F172A',
  },
  tdSub: {
    fontSize: 11,
    color: '#64748B',
  },
  td: {
    fontSize: 12,
    color: '#334155',
  },
  tdBold: {
    fontSize: 13,
    fontWeight: '700',
    color: '#0F172A',
  },
  totalsContainer: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    gap: 6,
  },
  totalRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  totalLabel: {
    fontSize: 13,
    color: '#475569',
  },
  totalVal: {
    fontSize: 13,
    color: '#0F172A',
    fontWeight: '600',
  },
  grandRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingTop: 10,
    marginTop: 4,
    borderTopWidth: 1.5,
  },
  grandLabel: {
    fontSize: 15,
    fontWeight: '800',
  },
  grandVal: {
    fontSize: 17,
    fontWeight: '800',
  },
  khataBox: {
    marginHorizontal: 16,
    marginBottom: 12,
    padding: 12,
    borderRadius: 10,
    backgroundColor: '#FEF2F2',
    borderWidth: 1,
    borderColor: '#FECACA',
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  khataLabel: {
    fontSize: 12,
    fontWeight: '700',
    color: '#991B1B',
    flex: 1,
  },
  khataAmount: {
    fontSize: 15,
    fontWeight: '800',
    color: '#DC2626',
  },
  bankBox: {
    marginHorizontal: 16,
    marginBottom: 12,
    padding: 12,
    borderRadius: 10,
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  notesBox: {
    marginHorizontal: 16,
    marginBottom: 10,
  },
  footerText: {
    textAlign: 'center',
    fontSize: 12,
    fontWeight: '600',
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderTopWidth: 1,
    borderTopColor: '#F1F5F9',
  },
});

export default InvoiceTemplatePreview;
