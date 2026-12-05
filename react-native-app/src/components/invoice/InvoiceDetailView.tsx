import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  RefreshControl,
  ActivityIndicator,
} from 'react-native';
import { useRoute, useNavigation } from '@react-navigation/native';
import apiClient from '../../api/apiClient';
import { useTheme } from '../../grocery/grocery_components/hooks/useTheme';
import { useSettings } from '../../navigation/context/SettingsContext';
import { useStore } from '../../navigation/context/StoreContext';
import { useToast } from '../common/ToastProvider';
import AppHeader from '../../grocery/grocery_components/components/layout/AppHeader';
import AppButton from '../../grocery/grocery_components/components/common/AppButton';
import AppIcon from '../../grocery/grocery_components/components/icons/AppIcon';
import InvoiceTemplatePreview, { InvoicePreviewData } from './InvoiceTemplatePreview';
import { shareInvoicePdf } from '../../utils/whatsappShare';
import { FullPageInvoiceSkeleton } from '../skeletons/FullPageSkeletons';

interface Props {
  billingApi: {
    getInvoiceDetail: (invoiceId: number | string) => Promise<any>;
  };
  isGrocery?: boolean;
}

export const InvoiceDetailView: React.FC<Props> = ({
  billingApi,
  isGrocery = false,
}) => {
  const route = useRoute<any>();
  const navigation = useNavigation<any>();
  const { colors } = useTheme();
  const { currencySymbol, invoiceTemplate, invoicePreferences } = useSettings();
  const { currentStore } = useStore();
  const { showToast } = useToast();

  const invoiceId = route?.params?.invoiceId ?? route?.params?.invoiceData?.id ?? route?.params?.invoiceData?.invoice_id;
  const initialData = route?.params?.invoiceData || null;

  const [invoice, setInvoice] = useState<any>(initialData);
  const [storeInfo, setStoreInfo] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(!initialData);
  const [refreshing, setRefreshing] = useState(false);
  const [sharingWaPdf, setSharingWaPdf] = useState(false);
  const [sharingPdf, setSharingPdf] = useState(false);

  const loadDetail = useCallback(
    async (showSpinner = false) => {
      try {
        if (showSpinner) setLoading(true);
        const [detailRes, infoRes] = await Promise.all([
          invoiceId ? billingApi.getInvoiceDetail(invoiceId).catch(() => null) : Promise.resolve(null),
          apiClient.get<any>('/stores/info').catch(() => null),
        ]);
        if (detailRes) {
          const resolved = (detailRes as any)?.invoice || detailRes;
          if (resolved && (resolved.id || resolved.invoice_code || resolved.invoice_number)) {
            setInvoice(resolved);
          }
        }
        if (infoRes) {
          setStoreInfo(infoRes);
        }
      } catch (err: any) {
        if (!invoice) {
          showToast(
            err?.response?.data?.detail || err?.message || 'Failed to load invoice details.',
            'error',
          );
        }
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [invoiceId, billingApi, showToast],
  );

  useEffect(() => {
    loadDetail(!initialData);
  }, [loadDetail]);

  const previewData: InvoicePreviewData | null = useMemo(() => {
    if (!invoice) return null;

    const basic = storeInfo?.basic_store_info || {};
    const owner = storeInfo?.store_owner_details || {};
    const addr = storeInfo?.store_address_details || {};
    const bank = invoice.bank_details || storeInfo?.bank_details || {};
    const biz = storeInfo?.business_details || {};

    const computedAddr = [addr.address_line1, addr.address_line2, addr.city, addr.state, addr.pincode]
      .filter((x) => typeof x === 'string' && x.trim().length > 0)
      .join(', ');

    const resolvedTemplate =
      invoice.template_id ||
      invoicePreferences.template_id ||
      invoiceTemplate ||
      'modern_orange';

    return {
      invoice_number: invoice.invoice_number || `INV-${invoice.id || invoiceId || ''}`,
      created_at: invoice.created_at,
      payment_method: invoice.payment_method,
      payment_status: invoice.payment_status,
      customer_name: invoice.customer_name || invoice.walk_in_name || 'Walk-in Customer',
      customer_phone: invoice.customer_phone || invoice.walk_in_phone || '',
      customer_balance: Number(invoice.customer_balance ?? invoice.due_amount ?? 0),
      subtotal: Number(invoice.subtotal ?? 0),
      tax_amount: Number(invoice.tax_amount ?? invoice.total_tax ?? 0),
      discount_amount: Number(invoice.discount_amount ?? 0),
      total_amount: Number(invoice.total_amount ?? invoice.grand_total ?? 0),
      paid_amount: Number(invoice.paid_amount ?? 0),
      due_amount: Number(invoice.due_amount ?? 0),
      notes: invoice.notes || '',
      template_id: resolvedTemplate,
      store_name:
        (invoice.store_name || basic.store_name || currentStore?.name || '').trim(),
      store_address: (invoice.store_address || computedAddr || '').trim(),
      store_phone: (invoice.store_phone || owner.owner_phone || biz.business_phone || '').trim(),
      store_email: (invoice.store_email || owner.owner_email || biz.business_email || '').trim(),
      owner_name: (invoice.owner_name || owner.owner_name || '').trim(),
      owner_phone: (invoice.owner_phone || owner.owner_phone || '').trim(),
      store_gst: (invoice.store_gst || biz.gst_number || '').trim(),
      store_pan: (invoice.store_pan || biz.pan_number || '').trim(),
      bank_details: bank,
      items: invoice.items || [],
      invoice_preferences: {
        ...invoicePreferences,
        ...(invoice.invoice_preferences || {}),
        accent_color:
          invoice.invoice_preferences?.accent_color ||
          invoicePreferences.accent_color ||
          '#F57C00',
      },
    };
  }, [invoice, storeInfo, currentStore, invoiceTemplate, invoicePreferences, invoiceId]);

  const buildShareCaption = (): string => {
    if (!previewData) return '';
    const lines = [
      previewData.store_name ? `*${previewData.store_name}*` : '*Invoice*',
      `Invoice No: ${previewData.invoice_number}`,
      `Customer: ${previewData.customer_name || 'Walk-in Customer'}`,
      `Total Amount: ${currencySymbol}${Number(previewData.total_amount || 0).toFixed(2)}`,
      `Paid: ${currencySymbol}${Number(previewData.paid_amount || 0).toFixed(2)}`,
    ];
    if (Number(previewData.due_amount || 0) > 0) {
      lines.push(`Due / Balance: ${currencySymbol}${Number(previewData.due_amount || 0).toFixed(2)}`);
    }
    return lines.join('\n');
  };

  const handleSharePdf = async (preferWhatsApp: boolean) => {
    const targetId = invoice?.id || invoice?.invoice_id || invoiceId;
    if (!targetId) {
      showToast('Invoice ID is missing. Cannot generate PDF.', 'error');
      return;
    }

    if (preferWhatsApp) {
      setSharingWaPdf(true);
    } else {
      setSharingPdf(true);
    }

    try {
      const result = await shareInvoicePdf({
        invoiceId: targetId,
        invoiceNumber: previewData?.invoice_number || String(targetId),
        isGrocery,
        message: buildShareCaption(),
        preferWhatsApp,
      });

      if (!result.ok) {
        showToast(result.error || 'Could not share invoice PDF.', 'error');
        return;
      }

      if (result.method === 'web_download') {
        showToast('Invoice PDF downloaded.', 'success');
      } else if (preferWhatsApp) {
        showToast('Opening WhatsApp with invoice PDF...', 'success');
      } else {
        showToast('Invoice PDF ready to share.', 'success');
      }
    } finally {
      setSharingWaPdf(false);
      setSharingPdf(false);
    }
  };

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <AppHeader
        title="Invoice Preview"
        subtitle={previewData?.invoice_number || 'Bill Details'}
        showBack
      />

      {loading && !previewData ? (
        <FullPageInvoiceSkeleton />
      ) : previewData ? (
        <>
          <ScrollView
            contentContainerStyle={styles.scrollContent}
            showsVerticalScrollIndicator={false}
            refreshControl={
              <RefreshControl
                refreshing={refreshing}
                onRefresh={() => {
                  setRefreshing(true);
                  loadDetail(false);
                }}
                colors={['#F57C00']}
              />
            }
          >
            <InvoiceTemplatePreview
              data={previewData}
              preferences={invoicePreferences}
              currencySymbol={currencySymbol}
            />
            <View style={{ height: 24 }} />
          </ScrollView>

          <View
            style={[
              styles.bottomBar,
              { backgroundColor: colors.card, borderTopColor: colors.border },
            ]}
          >
            <View style={styles.shareRow}>
              <AppButton
                title="Share PDF on WhatsApp"
                variant="primary"
                loading={sharingWaPdf}
                onPress={() => handleSharePdf(true)}
                icon={<AppIcon name="Share2" size={16} color="#FFFFFF" />}
                style={[styles.waPdfBtn, { flex: 1.5 }]}
              />
              <AppButton
                title="Share PDF"
                variant="outline"
                loading={sharingPdf}
                onPress={() => handleSharePdf(false)}
                icon={<AppIcon name="download" size={16} color="#F57C00" />}
                style={{ flex: 1 }}
              />
            </View>
            <AppButton
              title="Done / New Bill"
              variant="secondary"
              onPress={() => navigation.goBack()}
            />
          </View>
        </>
      ) : (
        <View style={styles.centerBox}>
          <Text style={[styles.loadingText, { color: colors.textSecondary }]}>
            Invoice record could not be loaded.
          </Text>
        </View>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1 },
  scrollContent: {
    padding: 16,
  },
  centerBox: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    gap: 10,
  },
  loadingText: {
    fontSize: 14,
  },
  bottomBar: {
    padding: 14,
    borderTopWidth: 1,
    gap: 10,
  },
  shareRow: {
    flexDirection: 'row',
    gap: 10,
  },
  waPdfBtn: {
    backgroundColor: '#16A34A',
  },
});

export default InvoiceDetailView;
