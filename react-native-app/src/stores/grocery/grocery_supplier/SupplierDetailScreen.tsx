import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  Share,
  Alert,
  Linking,
  Modal,
  ActivityIndicator,
} from 'react-native';
import { useNavigation, useRoute, RouteProp } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { RootStackParamList } from '../../../navigation/types';
import { useTheme } from '../grocery_components/hooks/useTheme';
import { useSettings } from '../../../navigation/context/SettingsContext';
import { useStore } from '../../../navigation/context/StoreContext';
import { useToast } from '../../../components/common/ToastProvider';
import apiClient from '../../../api/apiClient';
import supplierApi from '../grocery_components/services/supplierApi';
import AppHeader from '../grocery_components/components/layout/AppHeader';
import AppCard from '../grocery_components/components/common/AppCard';
import AppButton from '../grocery_components/components/common/AppButton';
import AppInput from '../grocery_components/components/common/AppInput';
import AppDropdown from '../grocery_components/components/common/AppDropdown';
import AppIcon from '../grocery_components/components/icons/AppIcon';
import PartyActionBar from '../../../components/partners/PartyActionBar';
import WhatsAppStatementModal from '../../../components/partners/WhatsAppStatementModal';
import { callPhoneNumber, buildStatementMessage } from '../../../utils/whatsappShare';
import { formatCurrency, formatDate } from '../grocery_components/utils/formatters';

const PAYMENT_METHODS = [
  { label: 'Bank Transfer (IMPS/NEFT/RTGS)', value: 'BANK_TRANSFER' },
  { label: 'UPI / QR', value: 'UPI' },
  { label: 'Cash', value: 'CASH' },
  { label: 'Cheque', value: 'CHEQUE' },
];

export const SupplierDetailScreen: React.FC = () => {
  const navigation = useNavigation<any>();
  const route = useRoute<any>();
  const supplierId = route.params?.supplierId;
  const initialName = route.params?.supplierName;

  const { colors, brandColors, isDark } = useTheme();
  const { currency, currencySymbol } = useSettings();
  const { currentStore } = useStore();
  const { showToast } = useToast();

  const [details, setDetails] = useState<any | null>(null);
  const [storeInfo, setStoreInfo] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [activeTab, setActiveTab] = useState<'orders' | 'payments'>('orders');

  // Statement modal
  const [showStatementModal, setShowStatementModal] = useState(false);
  const [statementMessage, setStatementMessage] = useState('');

  // Pay Supplier Modal
  const [showPayModal, setShowPayModal] = useState(false);
  const [payAmount, setPayAmount] = useState('');
  const [payMethod, setPayMethod] = useState('BANK_TRANSFER');
  const [payNotes, setPayNotes] = useState('');
  const [submittingPayment, setSubmittingPayment] = useState(false);

  const loadDetails = useCallback(async () => {
    if (!supplierId) return;
    try {
      const [data, infoRes] = await Promise.all([
        supplierApi.getSupplierDetails(supplierId),
        apiClient.get<any>('/stores/info').catch(() => null),
      ]);
      setDetails(data);
      if (infoRes) setStoreInfo(infoRes);
    } catch (err: any) {
      console.warn('Failed to load supplier details:', err);
      showToast(err?.response?.data?.detail || 'Unable to fetch supplier records.', 'error');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [supplierId, showToast]);

  useEffect(() => {
    loadDetails();
  }, [loadDetails]);

  const onRefresh = () => {
    setRefreshing(true);
    loadDetails();
  };

  const handleCall = async () => {
    const res = await callPhoneNumber(details?.supplier?.phone);
    if (!res.ok) {
      showToast(res.error || 'Supplier phone number not available.', 'error');
    }
  };

  const handleShareStatement = () => {
    if (!details) return;
    const supp = details.supplier || { name: initialName || 'Supplier', balance: 0 };
    const rawMetrics = details.metrics || details.summary || {};
    const orders = details.orders || [];
    const payments = details.payments || [];
    const totalPurchases = Number(
      rawMetrics.total_amount ?? rawMetrics.total_purchases ?? supp.total_purchase_amount ?? 0,
    );
    const totalPaid = Number(
      rawMetrics.total_paid ??
        payments.reduce((a: number, p: any) => a + Number(p.amount || 0), 0),
    );
    const payableBalance = Number(
      rawMetrics.pending_amount ??
        rawMetrics.payable_balance ??
        supp.pending_payment_amount ??
        supp.balance ??
        0,
    );

    const shopName =
      storeInfo?.basic_store_info?.store_name?.trim() ||
      currentStore?.name?.trim() ||
      '';
    const shopPhone =
      storeInfo?.store_owner_details?.owner_phone?.trim() ||
      storeInfo?.business_details?.business_phone?.trim() ||
      '';

    const msg = buildStatementMessage({
      partyType: 'supplier',
      partyName: supp.company_name || supp.name || initialName || 'Supplier',
      partyPhone: supp.phone || '',
      shopName,
      shopPhone,
      totalAmount: totalPurchases,
      paidAmount: totalPaid,
      outstandingBalance: payableBalance,
      currencySymbol,
      transactions: orders.map((ord: any) => ({
        reference: ord.order_number || `PO-${ord.id}`,
        date: ord.created_at || ord.order_date || '',
        amount: Number(ord.total_amount ?? 0),
        status: String(ord.order_status || ord.status || 'ORDERED').toUpperCase(),
      })),
    });

    setStatementMessage(msg);
    setShowStatementModal(true);
  };

  const handlePaySupplier = async () => {
    const amt = parseFloat(payAmount);
    if (!amt || amt <= 0) {
      showToast('Please enter a valid payment amount.', 'error');
      return;
    }

    setSubmittingPayment(true);
    try {
      await supplierApi.paySupplier(supplierId, {
        amount: amt,
        payment_method: payMethod,
        notes: payNotes.trim() || undefined,
      });

      setShowPayModal(false);
      setPayAmount('');
      setPayNotes('');
      showToast(`Recorded payment of ${formatCurrency(amt, currency)} to supplier.`, 'success');
      loadDetails();
    } catch (err: any) {
      showToast(err.response?.data?.detail || err.message || 'Failed to record supplier payment.', 'error');
    } finally {
      setSubmittingPayment(false);
    }
  };

  if (loading && !refreshing) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.background }}>
        <AppHeader title={initialName || 'Supplier Details'} showBack />
        <View style={styles.centerBox}>
          <ActivityIndicator size="large" color={brandColors.primaryOrange} />
          <Text style={[styles.loadingText, { color: colors.textSecondary }]}>Loading supplier ledger...</Text>
        </View>
      </View>
    );
  }

  const supp = details?.supplier || { name: initialName || 'Supplier', balance: 0 };
  const rawMetrics = details?.metrics || details?.summary || {};
  const orders = details?.orders || [];
  const receivedOrders = details?.received_orders || orders.filter((o: any) => String(o.status || o.order_status || '').toLowerCase() === 'received');
  const payments = details?.payments || [];
  const summ = {
    total_orders: rawMetrics.total_orders ?? supp.total_orders_count ?? orders.length,
    received_orders: rawMetrics.received_orders ?? supp.received_orders_count ?? receivedOrders.length,
    total_purchases: rawMetrics.total_amount ?? rawMetrics.total_purchases ?? supp.total_purchase_amount ?? 0,
    total_paid: rawMetrics.total_paid ?? payments.reduce((a: number, p: any) => a + Number(p.amount || 0), 0),
    payable_balance: rawMetrics.pending_amount ?? rawMetrics.payable_balance ?? supp.pending_payment_amount ?? supp.balance ?? 0,
  };

  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      <AppHeader
        title={supp.company_name || supp.name}
        showBack
        rightAction={
          <TouchableOpacity onPress={handleShareStatement} style={styles.shareBtn}>
            <AppIcon name="Share2" size={18} color={brandColors.primaryOrange} />
          </TouchableOpacity>
        }
      />

      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContainer}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[brandColors.primaryOrange]} />
        }
      >
        {/* 1. Supplier Profile Card */}
        <AppCard style={styles.profileCard}>
          <View style={styles.profileHeader}>
            <View
              style={[
                styles.avatar,
                {
                  backgroundColor: isDark ? colors.badgeOrangeBg : brandColors.lightOrange,
                  borderColor: isDark ? brandColors.darkOrange : '#FFE0B2',
                },
              ]}
            >
              <AppIcon name="Truck" size={24} color={brandColors.primaryOrange} />
            </View>
            <View style={{ flex: 1, marginLeft: 12 }}>
              <Text style={[styles.suppName, { color: colors.textPrimary }]}>{supp.company_name || supp.name}</Text>
              {supp.company_name && supp.name ? (
                <Text style={[styles.suppContact, { color: colors.textSecondary }]}>Contact Person: {supp.name}</Text>
              ) : null}
              {supp.phone ? (
                <TouchableOpacity onPress={handleCall} style={styles.phoneClickRow}>
                  <AppIcon name="Phone" size={13} color={brandColors.primaryOrange} />
                  <Text style={[styles.phoneClickText, { color: brandColors.primaryOrange }]}>{supp.phone}</Text>
                </TouchableOpacity>
              ) : null}
              {supp.gst_number ? (
                <Text style={[styles.gstText, { color: colors.textSecondary }]}>GSTIN: {supp.gst_number}</Text>
              ) : null}
              {supp.address ? (
                <Text style={[styles.addressText, { color: colors.textSecondary }]}>{supp.address}</Text>
              ) : null}
              {supp.bank_name || supp.account_number || supp.ifsc || supp.upi_id ? (
                <View style={{ marginTop: 6, paddingTop: 6, borderTopWidth: 1, borderTopColor: colors.borderLight }}>
                  <Text style={{ fontSize: 11, fontWeight: '700', color: brandColors.primaryOrange }}>BANK / UPI DETAILS</Text>
                  {supp.bank_name || supp.account_holder ? (
                    <Text style={{ fontSize: 12, color: colors.textSecondary }}>
                      {[supp.bank_name, supp.account_holder].filter(Boolean).join(' • ')}
                    </Text>
                  ) : null}
                  {supp.account_number || supp.ifsc ? (
                    <Text style={{ fontSize: 12, color: colors.textSecondary }}>
                      {[supp.account_number ? `A/C: ${supp.account_number}` : '', supp.ifsc ? `IFSC: ${supp.ifsc}` : ''].filter(Boolean).join(' | ')}
                    </Text>
                  ) : null}
                  {supp.upi_id ? (
                    <Text style={{ fontSize: 12, color: colors.textSecondary }}>UPI: {supp.upi_id}</Text>
                  ) : null}
                </View>
              ) : null}
            </View>
          </View>

          {/* Quick Action Buttons */}
          <PartyActionBar
            onCall={handleCall}
            onStatement={handleShareStatement}
            onPayment={() => {
              setPayAmount(String(summ.payable_balance || supp.balance || ''));
              setShowPayModal(true);
            }}
            paymentLabel="Pay Supplier"
            hasPhone={Boolean(supp.phone)}
            isDark={isDark}
            primaryColor={brandColors.primaryOrange}
          />
        </AppCard>

        {/* 2. Summary Metrics */}
        <View style={styles.metricsGrid}>
          <AppCard style={styles.metricCard}>
            <Text style={[styles.metricLabel, { color: colors.textSecondary }]}>TOTAL ORDERS</Text>
            <Text style={[styles.metricValue, { color: colors.textPrimary }]}>{summ.total_orders ?? orders.length}</Text>
          </AppCard>

          <AppCard style={styles.metricCard}>
            <Text style={[styles.metricLabel, { color: colors.textSecondary }]}>TOTAL PURCHASES</Text>
            <Text style={[styles.metricValue, { color: colors.textPrimary }]}>
              {formatCurrency(summ.total_purchases, currency)}
            </Text>
          </AppCard>

          <AppCard style={styles.metricCard}>
            <Text style={[styles.metricLabel, { color: colors.textSecondary }]}>TOTAL PAID</Text>
            <Text style={[styles.metricValue, { color: '#16A34A' }]}>
              {formatCurrency(summ.total_paid, currency)}
            </Text>
          </AppCard>

          <AppCard style={[styles.metricCard, { borderLeftWidth: 3, borderLeftColor: '#DC2626' }]}>
            <Text style={[styles.metricLabel, { color: '#DC2626' }]}>PAYABLE BALANCE</Text>
            <Text style={[styles.metricValue, { color: '#DC2626' }]}>
              {formatCurrency(summ.payable_balance ?? supp.balance ?? 0, currency)}
            </Text>
          </AppCard>
        </View>

        {/* 3. Section Tabs: Orders vs Payments */}
        <View style={[styles.filterTabs, { backgroundColor: colors.surfaceSubtle }]}>
          <TouchableOpacity
            style={[styles.filterTab, activeTab === 'orders' && [styles.filterTabActive, { backgroundColor: colors.surface }]]}
            onPress={() => setActiveTab('orders')}
          >
            <Text
              style={[
                styles.filterTabText,
                { color: colors.textSecondary },
                activeTab === 'orders' && [styles.filterTabTextActive, { color: brandColors.primaryOrange }],
              ]}
            >
              Purchase Orders ({orders.length})
            </Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.filterTab, activeTab === 'payments' && [styles.filterTabActive, { backgroundColor: colors.surface }]]}
            onPress={() => setActiveTab('payments')}
          >
            <Text
              style={[
                styles.filterTabText,
                { color: colors.textSecondary },
                activeTab === 'payments' && [styles.filterTabTextActive, { color: brandColors.primaryOrange }],
              ]}
            >
              Payment History ({payments.length})
            </Text>
          </TouchableOpacity>
        </View>

        {/* 4. Tab Content */}
        {activeTab === 'orders' ? (
          orders.length === 0 ? (
            <View style={[styles.emptyBox, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
              <AppIcon name="Package" size={36} color={colors.textMuted} />
              <Text style={[styles.emptyText, { color: colors.textSecondary }]}>No purchase orders for this supplier.</Text>
            </View>
          ) : (
            orders.map((ord: any) => {
              const ordStatus = String(ord.order_status || ord.status || 'PLACED').toUpperCase();
              const pmtStatus = String(ord.payment_status || 'PENDING').toUpperCase();
              const isRec = ordStatus === 'RECEIVED';
              return (
              <AppCard key={ord.id} style={styles.itemCard}>
                <View style={styles.itemHeader}>
                  <View>
                    <Text style={[styles.itemNumber, { color: colors.textPrimary }]}>{ord.order_code || ord.order_number || `ORD-${ord.id}`}</Text>
                    <Text style={[styles.itemDate, { color: colors.textSecondary }]}>{formatDate(ord.created_at || '')}</Text>
                  </View>
                  <View style={[styles.badge, isRec ? styles.badgeGreen : styles.badgeAmber]}>
                    <Text style={[styles.badgeText, isRec ? styles.badgeTextGreen : styles.badgeTextAmber]}>
                      {ordStatus}
                    </Text>
                  </View>
                </View>
                <View style={[styles.itemFooter, { borderTopColor: colors.borderLight }]}>
                  <Text style={[styles.itemAmount, { color: colors.textPrimary }]}>
                    Total: {formatCurrency(ord.total_amount, currency)}
                  </Text>
                  <Text style={[styles.itemSub, { color: colors.textSecondary }]}>
                    Payment: {pmtStatus}
                  </Text>
                </View>
              </AppCard>
            );
            })
          )
        ) : (
          payments.length === 0 ? (
            <View style={[styles.emptyBox, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
              <AppIcon name="CreditCard" size={36} color={colors.textMuted} />
              <Text style={[styles.emptyText, { color: colors.textSecondary }]}>No payment records found.</Text>
            </View>
          ) : (
            payments.map((pmt: any) => (
              <AppCard key={pmt.id} style={styles.itemCard}>
                <View style={styles.itemHeader}>
                  <View>
                    <Text style={[styles.itemNumber, { color: colors.textPrimary }]}>Paid: {formatCurrency(pmt.amount, currency)}</Text>
                    <Text style={[styles.itemDate, { color: colors.textSecondary }]}>{formatDate(pmt.created_at || pmt.payment_date || '')}</Text>
                  </View>
                  <View style={[styles.badge, styles.badgeGreen]}>
                    <Text style={[styles.badgeText, styles.badgeTextGreen]}>
                      {pmt.payment_method || 'BANK'}
                    </Text>
                  </View>
                </View>
                {pmt.notes ? (
                  <Text style={[styles.pmtNotes, { color: colors.textSecondary }]}>Ref: {pmt.notes}</Text>
                ) : null}
              </AppCard>
            ))
          )
        )}
      </ScrollView>

      {/* Pay Supplier Modal */}
      <Modal visible={showPayModal} transparent animationType="slide">
        <View style={styles.modalOverlay}>
          <View style={[styles.modalContent, { backgroundColor: colors.surface }]}>
            <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>Record Supplier Payment</Text>
            <Text style={[styles.modalSub, { color: colors.textSecondary }]}>
              Paying {supp.company_name || supp.name} will be debited from payable balance.
            </Text>

            <View style={styles.balanceReminderBox}>
              <Text style={styles.balanceReminderLabel}>Payable Balance:</Text>
              <Text style={styles.balanceReminderVal}>
                {formatCurrency(summ.payable_balance ?? supp.balance ?? 0, currency)}
              </Text>
            </View>

            <AppInput
              label={`Amount to Pay (${currencySymbol}) *`}
              placeholder="0.00"
              value={payAmount}
              onChangeText={setPayAmount}
              keyboardType="decimal-pad"
            />

            <AppDropdown
              label="Payment Method"
              options={PAYMENT_METHODS}
              selectedValue={payMethod}
              onSelect={setPayMethod}
            />

            <AppInput
              label="Notes / Transaction Ref (Optional)"
              placeholder="e.g. UTR 412356789 via HDFC Bank"
              value={payNotes}
              onChangeText={setPayNotes}
            />

            <View style={styles.modalActions}>
              <AppButton
                title="Cancel"
                variant="outline"
                onPress={() => setShowPayModal(false)}
                style={{ flex: 1, marginRight: 8 }}
              />
              <AppButton
                title="Confirm Payment"
                onPress={handlePaySupplier}
                loading={submittingPayment}
                style={{ flex: 1 }}
              />
            </View>
          </View>
        </View>
      </Modal>

      <WhatsAppStatementModal
        visible={showStatementModal}
        onClose={() => setShowStatementModal(false)}
        partyName={supp.company_name || supp.name || initialName || 'Supplier'}
        partyType="supplier"
        phone={supp.phone || ''}
        initialMessage={statementMessage}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  scrollContainer: {
    padding: 16,
    paddingBottom: 40,
  },
  shareBtn: {
    padding: 6,
  },
  centerBox: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  loadingText: {
    marginTop: 12,
    fontSize: 14,
    color: '#64748B',
  },
  profileCard: {
    padding: 16,
    marginBottom: 16,
  },
  profileHeader: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  avatar: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: '#FFF3E0',
    borderWidth: 1,
    borderColor: '#FFE0B2',
    alignItems: 'center',
    justifyContent: 'center',
  },
  suppName: {
    fontSize: 18,
    fontWeight: '800',
    color: '#222222',
  },
  suppContact: {
    fontSize: 13,
    color: '#64748B',
    marginTop: 2,
  },
  phoneClickRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    marginTop: 3,
  },
  phoneClickText: {
    fontSize: 13,
    fontWeight: '700',
    color: '#F57C00',
  },
  gstText: {
    fontSize: 11,
    color: '#64748B',
    marginTop: 2,
  },
  addressText: {
    fontSize: 12,
    color: '#64748B',
    marginTop: 2,
  },
  quickActionsRow: {
    flexDirection: 'row',
    marginTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#F1F5F9',
    paddingTop: 12,
  },
  metricsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
    marginBottom: 16,
  },
  metricCard: {
    flex: 1,
    minWidth: '47%',
    padding: 12,
  },
  metricLabel: {
    fontSize: 10,
    fontWeight: '700',
    color: '#64748B',
    textTransform: 'uppercase',
  },
  metricValue: {
    fontSize: 16,
    fontWeight: '800',
    color: '#1E293B',
    marginTop: 4,
  },
  filterTabs: {
    flexDirection: 'row',
    backgroundColor: '#F1F5F9',
    borderRadius: 8,
    padding: 4,
    marginBottom: 16,
  },
  filterTab: {
    flex: 1,
    paddingVertical: 8,
    alignItems: 'center',
    borderRadius: 6,
  },
  filterTabActive: {
    backgroundColor: '#FFFFFF',
    elevation: 1,
    shadowColor: '#000',
    shadowOpacity: 0.05,
    shadowRadius: 2,
  },
  filterTabText: {
    fontSize: 12,
    fontWeight: '600',
    color: '#64748B',
  },
  filterTabTextActive: {
    color: '#F57C00',
    fontWeight: '700',
  },
  emptyBox: {
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#E2E8F0',
  },
  emptyText: {
    marginTop: 8,
    fontSize: 13,
    color: '#64748B',
  },
  itemCard: {
    marginBottom: 10,
    padding: 12,
  },
  itemHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  itemNumber: {
    fontSize: 14,
    fontWeight: '700',
    color: '#1E293B',
  },
  itemDate: {
    fontSize: 11,
    color: '#64748B',
    marginTop: 2,
  },
  badge: {
    paddingVertical: 3,
    paddingHorizontal: 8,
    borderRadius: 4,
  },
  badgeGreen: {
    backgroundColor: '#DCFCE7',
  },
  badgeAmber: {
    backgroundColor: '#FEF3C7',
  },
  badgeText: {
    fontSize: 10,
    fontWeight: '800',
  },
  badgeTextGreen: {
    color: '#166534',
  },
  badgeTextAmber: {
    color: '#B45309',
  },
  itemFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    borderTopWidth: 1,
    borderTopColor: '#F1F5F9',
    marginTop: 8,
    paddingTop: 8,
  },
  itemAmount: {
    fontSize: 13,
    fontWeight: '700',
    color: '#1E293B',
  },
  itemSub: {
    fontSize: 12,
    color: '#64748B',
  },
  pmtNotes: {
    fontSize: 12,
    color: '#64748B',
    marginTop: 4,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'center',
    padding: 20,
  },
  modalContent: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    padding: 20,
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: '#222222',
    marginBottom: 4,
  },
  modalSub: {
    fontSize: 12,
    color: '#64748B',
    marginBottom: 12,
  },
  balanceReminderBox: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    backgroundColor: '#FEE2E2',
    padding: 10,
    borderRadius: 8,
    marginBottom: 12,
  },
  balanceReminderLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: '#991B1B',
  },
  balanceReminderVal: {
    fontSize: 14,
    fontWeight: '800',
    color: '#DC2626',
  },
  modalActions: {
    flexDirection: 'row',
    marginTop: 16,
  },
});

export default SupplierDetailScreen;
