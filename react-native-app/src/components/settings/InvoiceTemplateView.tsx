import React, { useState, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Switch,
  Modal,
  Platform,
} from 'react-native';
import { useTheme } from '../../grocery/grocery_components/hooks/useTheme';
import { useFocusEffect } from '../../grocery/grocery_components/hooks/useFocusEffect';
import { useSettings, InvoicePreferences } from '../../navigation/context/SettingsContext';
import { useStore } from '../../navigation/context/StoreContext';
import { useToast } from '../common/ToastProvider';
import AppHeader from '../../grocery/grocery_components/components/layout/AppHeader';
import AppCard from '../../grocery/grocery_components/components/common/AppCard';
import AppButton from '../../grocery/grocery_components/components/common/AppButton';
import AppInput from '../../grocery/grocery_components/components/common/AppInput';
import AppIcon from '../../grocery/grocery_components/components/icons/AppIcon';
import InvoiceTemplatePreview, {
  INVOICE_COLOR_PALETTE,
  INVOICE_TEMPLATE_META,
  InvoicePreviewData,
} from '../invoice/InvoiceTemplatePreview';

interface Props {
  storeService: {
    getStoreInfo: () => Promise<any>;
  };
}

export const InvoiceTemplateView: React.FC<Props> = ({ storeService }) => {
  const { colors, isDark } = useTheme();
  const { currencySymbol, invoicePreferences, setInvoicePreferences } = useSettings();
  const { currentStore } = useStore();
  const { showToast } = useToast();

  const [selectedTpl, setSelectedTpl] = useState<string>(
    invoicePreferences.template_id || 'modern_orange',
  );
  const [draftPrefs, setDraftPrefs] = useState<InvoicePreferences>(invoicePreferences);
  const [storeInfo, setStoreInfo] = useState<any>(null);
  const [previewTplId, setPreviewTplId] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useFocusEffect(
    useCallback(() => {
      setSelectedTpl(invoicePreferences.template_id || 'modern_orange');
      setDraftPrefs(invoicePreferences);
      let active = true;
      storeService
        .getStoreInfo()
        .then((res) => {
          if (active) setStoreInfo(res);
        })
        .catch(() => {});
      return () => {
        active = false;
      };
    }, [invoicePreferences, storeService]),
  );

  const previewData: InvoicePreviewData = useMemo(() => {
    const basic = storeInfo?.basic_store_info || {};
    const owner = storeInfo?.store_owner_details || {};
    const addr = storeInfo?.store_address_details || {};
    const bank = storeInfo?.bank_details || {};
    const biz = storeInfo?.business_details || {};

    const fullAddr = [addr.address_line1, addr.address_line2, addr.city, addr.state, addr.pincode]
      .filter((x) => typeof x === 'string' && x.trim().length > 0)
      .join(', ');

    return {
      invoice_number: 'INV-PREVIEW-001',
      created_at: new Date().toISOString(),
      payment_method: 'KHATA',
      payment_status: 'UNPAID',
      customer_name: 'Walk-in / Khata Customer',
      customer_phone: '',
      customer_balance: 540,
      subtotal: 500,
      tax_amount: 40,
      discount_amount: 0,
      total_amount: 540,
      paid_amount: 0,
      due_amount: 540,
      template_id: previewTplId || selectedTpl,
      store_name: (basic.store_name || currentStore?.name || '').trim() || 'Your Store Name',
      store_address: fullAddr,
      store_phone: owner.owner_phone || biz.business_phone || '',
      store_email: owner.owner_email || biz.business_email || '',
      owner_name: owner.owner_name || '',
      owner_phone: owner.owner_phone || '',
      store_gst: biz.gst_number || '',
      store_pan: biz.pan_number || '',
      bank_details: bank,
      items: [
        { product_name: 'Sample Item A', quantity: 2, unit: 'PCS', selling_price: 150, gst_rate: 5, total: 300 },
        { product_name: 'Sample Item B', quantity: 1, unit: 'KG', selling_price: 200, gst_rate: 12, total: 200 },
      ],
      invoice_preferences: draftPrefs,
    };
  }, [storeInfo, currentStore, previewTplId, selectedTpl, draftPrefs]);

  const handleSelectTemplate = async (tplId: string) => {
    setSelectedTpl(tplId);
    const meta = INVOICE_TEMPLATE_META.find((t) => t.id === tplId);
    const next = {
      ...draftPrefs,
      template_id: tplId,
      accent_color: draftPrefs.accent_color || meta?.accent || '#F57C00',
    };
    setDraftPrefs(next);
    try {
      await setInvoicePreferences(next);
      showToast(`"${meta?.name || tplId}" template selected for new bills.`, 'success');
    } catch (err: any) {
      showToast(
        err?.response?.data?.detail || err?.message || 'Failed to save selected template.',
        'error',
      );
    }
  };

  const handleSelectColor = async (hex: string) => {
    const next = { ...draftPrefs, template_id: selectedTpl, accent_color: hex };
    setDraftPrefs(next);
    try {
      await setInvoicePreferences(next);
      showToast('Invoice accent color updated.', 'success');
    } catch (err: any) {
      showToast(err?.message || 'Failed to save invoice color.', 'error');
    }
  };

  const handleSaveAll = async () => {
    setSaving(true);
    try {
      await setInvoicePreferences({ ...draftPrefs, template_id: selectedTpl });
      showToast('Invoice template & customization saved.', 'success');
    } catch (err: any) {
      showToast(
        err?.response?.data?.detail || err?.message || 'Failed to save invoice settings.',
        'error',
      );
    } finally {
      setSaving(false);
    }
  };

  const togglePref = (key: keyof InvoicePreferences, val: boolean) => {
    setDraftPrefs((prev) => ({ ...prev, [key]: val }));
  };

  const realStoreName =
    storeInfo?.basic_store_info?.store_name?.trim() ||
    currentStore?.name?.trim() ||
    'Your Store';

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <AppHeader
        title="Invoice Templates"
        subtitle="Select & customize invoice format for new bills"
        showBack
      />

      <ScrollView contentContainerStyle={styles.scrollContent} showsVerticalScrollIndicator={false}>
        <Text style={[styles.sectionHeading, { color: colors.textPrimary }]}>
          Available Templates
        </Text>
        <Text style={[styles.sectionHint, { color: colors.textSecondary }]}>
          Selected template applies to new bill previews and PDFs without changing older saved bills.
        </Text>

        {/* Template Visual Preview Boxes */}
        <View style={styles.cardsGrid}>
          {INVOICE_TEMPLATE_META.map((tpl) => {
            const isSelected = selectedTpl === tpl.id;
            return (
              <View
                key={tpl.id}
                style={[
                  styles.templateCard,
                  {
                    backgroundColor: colors.card,
                    borderColor: isSelected ? '#F57C00' : isDark ? '#334155' : '#E2E8F0',
                    borderWidth: isSelected ? 2 : 1,
                  },
                ]}
              >
                {/* Mini Visual Preview Box */}
                <TouchableOpacity
                  activeOpacity={0.85}
                  onPress={() => handleSelectTemplate(tpl.id)}
                >
                  <View
                    style={[
                      styles.miniPreviewBox,
                      {
                        backgroundColor: '#FFFFFF',
                        borderColor: isSelected ? tpl.accent : '#E2E8F0',
                      },
                    ]}
                  >
                    <View style={[styles.miniBanner, { backgroundColor: tpl.tint }]}>
                      <View style={[styles.miniAccentStrip, { backgroundColor: tpl.accent }]} />
                      <Text numberOfLines={1} style={[styles.miniStoreName, { color: tpl.accent }]}>
                        {realStoreName}
                      </Text>
                      <Text style={styles.miniInvBadge}>TAX INVOICE</Text>
                    </View>
                    <View style={styles.miniBody}>
                      <View style={styles.miniRow}>
                        <View style={styles.miniLineLong} />
                        <View style={styles.miniLineShort} />
                      </View>
                      <View style={styles.miniRow}>
                        <View style={styles.miniLineMed} />
                        <View style={styles.miniLineShort} />
                      </View>
                      <View style={[styles.miniTotalBar, { backgroundColor: tpl.tint }]}>
                        <Text style={[styles.miniTotalText, { color: tpl.accent }]}>
                          TOTAL: {currencySymbol}540.00
                        </Text>
                      </View>
                    </View>
                  </View>
                </TouchableOpacity>

                {/* Info & Actions */}
                <View style={styles.cardMeta}>
                  <View style={styles.cardTitleRow}>
                    <Text style={[styles.tplName, { color: colors.textPrimary }]}>{tpl.name}</Text>
                    {isSelected ? (
                      <View style={styles.selectedBadge}>
                        <AppIcon name="check" size={12} color="#FFFFFF" />
                        <Text style={styles.selectedBadgeText}>Selected</Text>
                      </View>
                    ) : (
                      <View
                        style={[
                          styles.tagPill,
                          { backgroundColor: isDark ? '#1E293B' : '#FFF3E0' },
                        ]}
                      >
                        <Text style={styles.tagPillText}>{tpl.badge}</Text>
                      </View>
                    )}
                  </View>
                  <Text style={[styles.tplSub, { color: colors.textSecondary }]}>
                    {tpl.subtitle}
                  </Text>

                  <View style={styles.cardActions}>
                    <TouchableOpacity
                      style={[
                        styles.previewBtn,
                        { borderColor: '#F57C00', backgroundColor: isDark ? '#2D241C' : '#FFFBF7' },
                      ]}
                      onPress={() => setPreviewTplId(tpl.id)}
                    >
                      <AppIcon name="Eye" size={14} color="#F57C00" />
                      <Text style={styles.previewBtnText}>Preview</Text>
                    </TouchableOpacity>

                    <TouchableOpacity
                      style={[
                        styles.selectBtn,
                        {
                          backgroundColor: isSelected ? '#F57C00' : isDark ? '#334155' : '#F1F5F9',
                        },
                      ]}
                      onPress={() => handleSelectTemplate(tpl.id)}
                    >
                      <Text
                        style={[
                          styles.selectBtnText,
                          { color: isSelected ? '#FFFFFF' : colors.textPrimary },
                        ]}
                      >
                        {isSelected ? 'Active' : 'Use Template'}
                      </Text>
                    </TouchableOpacity>
                  </View>
                </View>
              </View>
            );
          })}
        </View>

        {/* Color Accent Selector */}
        <AppCard style={styles.customCard}>
          <View style={styles.customHeader}>
            <AppIcon name="sun" size={18} color={draftPrefs.accent_color || '#F57C00'} />
            <Text style={[styles.customTitle, { color: colors.textPrimary }]}>
              Invoice PDF Accent Color
            </Text>
          </View>
          <Text style={[styles.customHint, { color: colors.textSecondary }]}>
            Applies to template headers, badges, and generated PDF tables.
          </Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
            {INVOICE_COLOR_PALETTE.map((c) => {
              const active =
                String(draftPrefs.accent_color || '#F57C00').toUpperCase() === c.hex.toUpperCase();
              return (
                <TouchableOpacity
                  key={c.hex}
                  onPress={() => handleSelectColor(c.hex)}
                  style={{
                    flexDirection: 'row',
                    alignItems: 'center',
                    gap: 8,
                    paddingHorizontal: 12,
                    paddingVertical: 8,
                    borderRadius: 12,
                    borderWidth: active ? 2 : 1,
                    borderColor: active ? c.hex : isDark ? '#334155' : '#E2E8F0',
                    backgroundColor: active ? c.tint : isDark ? '#1E293B' : '#FFFFFF',
                  }}
                >
                  <View
                    style={{
                      width: 16,
                      height: 16,
                      borderRadius: 8,
                      backgroundColor: c.hex,
                      alignItems: 'center',
                      justifyContent: 'center',
                    }}
                  >
                    {active ? <AppIcon name="check" size={10} color="#FFFFFF" /> : null}
                  </View>
                  <Text
                    style={{
                      fontSize: 12.5,
                      fontWeight: '700',
                      color: active ? c.hex : colors.textPrimary,
                    }}
                  >
                    {c.label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>
        </AppCard>

        {/* Invoice Customization Options */}
        <AppCard style={styles.customCard}>
          <View style={styles.customHeader}>
            <AppIcon name="settings" size={18} color="#F57C00" />
            <Text style={[styles.customTitle, { color: colors.textPrimary }]}>
              Invoice Content Customization
            </Text>
          </View>
          <Text style={[styles.customHint, { color: colors.textSecondary }]}>
            Uses your saved Store Information automatically. Blank fields are omitted.
          </Text>

          {[
            {
              key: 'show_store_address' as const,
              label: 'Show Store Address',
              sub: 'Include shop street, city & pincode',
            },
            {
              key: 'show_owner_contact' as const,
              label: 'Show Owner & Contact Phone',
              sub: 'Include owner name & business phone',
            },
            {
              key: 'show_gst' as const,
              label: 'Show GSTIN & PAN Details',
              sub: 'Display saved tax registration numbers',
            },
            {
              key: 'show_bank_details' as const,
              label: 'Show Bank & UPI Details',
              sub: 'Print bank account, IFSC & UPI ID on bills',
            },
            {
              key: 'show_khata_balance' as const,
              label: 'Show Khata Outstanding Balance',
              sub: 'Highlight pending customer balance on credit bills',
            },
          ].map((opt) => (
            <View
              key={opt.key}
              style={[
                styles.switchRow,
                { borderBottomColor: isDark ? '#334155' : '#F1F5F9' },
              ]}
            >
              <View style={{ flex: 1, paddingRight: 10 }}>
                <Text style={[styles.switchLabel, { color: colors.textPrimary }]}>{opt.label}</Text>
                <Text style={[styles.switchSub, { color: colors.textSecondary }]}>{opt.sub}</Text>
              </View>
              <Switch
                value={Boolean(draftPrefs[opt.key])}
                onValueChange={(v) => togglePref(opt.key, v)}
                trackColor={{ false: '#CBD5E1', true: '#FDBA74' }}
                thumbColor={draftPrefs[opt.key] ? '#F57C00' : '#F8FAFC'}
              />
            </View>
          ))}

          <View style={{ marginTop: 12 }}>
            <AppInput
              label="Invoice Footer Note"
              placeholder="e.g., Thank you for shopping with us!"
              value={draftPrefs.footer_note}
              onChangeText={(t) => setDraftPrefs((prev) => ({ ...prev, footer_note: t }))}
            />
          </View>

          <View style={styles.footerBtns}>
            <AppButton
              title="Preview Live Layout"
              variant="outline"
              onPress={() => setPreviewTplId(selectedTpl)}
              style={{ flex: 1 }}
            />
            <AppButton
              title="Save Settings"
              variant="primary"
              loading={saving}
              onPress={handleSaveAll}
              style={{ flex: 1.2 }}
            />
          </View>
        </AppCard>

        <View style={{ height: 32 }} />
      </ScrollView>

      {/* Full Live Invoice Preview Modal */}
      <Modal
        visible={previewTplId !== null}
        transparent
        animationType="slide"
        onRequestClose={() => setPreviewTplId(null)}
      >
        <View style={styles.modalOverlay}>
          <View style={[styles.modalSheet, { backgroundColor: colors.background }]}>
            <View style={[styles.modalHeader, { backgroundColor: colors.card }]}>
              <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
                {INVOICE_TEMPLATE_META.find((t) => t.id === previewTplId)?.name || 'Template'}{' '}
                Preview
              </Text>
              <TouchableOpacity onPress={() => setPreviewTplId(null)} style={{ padding: 6 }}>
                <AppIcon name="X" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>

            <ScrollView contentContainerStyle={{ padding: 16 }}>
              <InvoiceTemplatePreview
                data={{ ...previewData, template_id: previewTplId || selectedTpl }}
                preferences={draftPrefs}
                currencySymbol={currencySymbol}
              />
            </ScrollView>

            <View style={[styles.modalFooter, { backgroundColor: colors.card }]}>
              <AppButton
                title="Close"
                variant="outline"
                onPress={() => setPreviewTplId(null)}
                style={{ flex: 1 }}
              />
              <AppButton
                title="Select This Template"
                variant="primary"
                onPress={async () => {
                  const chosen = previewTplId || selectedTpl;
                  setPreviewTplId(null);
                  await handleSelectTemplate(chosen);
                }}
                style={{ flex: 1.4 }}
              />
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1 },
  scrollContent: {
    padding: 16,
  },
  sectionHeading: {
    fontSize: 17,
    fontWeight: '800',
  },
  sectionHint: {
    fontSize: 13,
    marginTop: 4,
    marginBottom: 14,
    lineHeight: 18,
  },
  cardsGrid: {
    gap: 14,
    marginBottom: 18,
    ...(Platform.OS === 'web'
      ? { flexDirection: 'row', flexWrap: 'wrap' }
      : {}),
  },
  templateCard: {
    borderRadius: 16,
    padding: 14,
    elevation: 1,
    ...(Platform.OS === 'web' ? { width: '48.5%', minWidth: 280 } : { width: '100%' }),
  },
  miniPreviewBox: {
    borderRadius: 12,
    borderWidth: 1.2,
    overflow: 'hidden',
    marginBottom: 12,
  },
  miniBanner: {
    padding: 10,
    position: 'relative',
  },
  miniAccentStrip: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    height: 4,
  },
  miniStoreName: {
    fontSize: 13,
    fontWeight: '800',
    marginTop: 2,
  },
  miniInvBadge: {
    fontSize: 9,
    fontWeight: '700',
    color: '#64748B',
    marginTop: 2,
    letterSpacing: 0.5,
  },
  miniBody: {
    padding: 10,
    gap: 7,
  },
  miniRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  miniLineLong: {
    height: 7,
    width: '58%',
    borderRadius: 4,
    backgroundColor: '#E2E8F0',
  },
  miniLineMed: {
    height: 7,
    width: '44%',
    borderRadius: 4,
    backgroundColor: '#E2E8F0',
  },
  miniLineShort: {
    height: 7,
    width: '22%',
    borderRadius: 4,
    backgroundColor: '#CBD5E1',
  },
  miniTotalBar: {
    marginTop: 4,
    paddingVertical: 5,
    paddingHorizontal: 8,
    borderRadius: 6,
    alignItems: 'flex-end',
  },
  miniTotalText: {
    fontSize: 10,
    fontWeight: '800',
  },
  cardMeta: {
    gap: 6,
  },
  cardTitleRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  tplName: {
    fontSize: 16,
    fontWeight: '800',
  },
  selectedBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: '#F57C00',
    paddingHorizontal: 9,
    paddingVertical: 4,
    borderRadius: 999,
  },
  selectedBadgeText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: '800',
  },
  tagPill: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 999,
  },
  tagPillText: {
    color: '#EA580C',
    fontSize: 11,
    fontWeight: '700',
  },
  tplSub: {
    fontSize: 12,
    lineHeight: 17,
  },
  cardActions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 8,
  },
  previewBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    borderWidth: 1,
    borderRadius: 10,
    paddingVertical: 9,
  },
  previewBtnText: {
    fontSize: 13,
    fontWeight: '700',
    color: '#F57C00',
  },
  selectBtn: {
    flex: 1.2,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 10,
    paddingVertical: 9,
  },
  selectBtnText: {
    fontSize: 13,
    fontWeight: '700',
  },
  customCard: {
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#FED7AA',
  },
  customHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  customTitle: {
    fontSize: 16,
    fontWeight: '800',
  },
  customHint: {
    fontSize: 12,
    marginTop: 4,
    marginBottom: 10,
  },
  switchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 11,
    borderBottomWidth: 1,
  },
  switchLabel: {
    fontSize: 14,
    fontWeight: '600',
  },
  switchSub: {
    fontSize: 12,
    marginTop: 2,
  },
  footerBtns: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 10,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.6)',
    justifyContent: 'center',
    padding: 12,
  },
  modalSheet: {
    borderRadius: 18,
    maxHeight: '90%',
    overflow: 'hidden',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: '#E2E8F0',
  },
  modalTitle: {
    fontSize: 16,
    fontWeight: '800',
  },
  modalFooter: {
    flexDirection: 'row',
    gap: 10,
    padding: 14,
    borderTopWidth: 1,
    borderTopColor: '#E2E8F0',
  },
});

export default InvoiceTemplateView;
