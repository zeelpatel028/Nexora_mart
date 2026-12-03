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
import customerApi from '../grocery_components/services/customerApi';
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

type CustomerDetailNavProp = NativeStackNavigationProp<RootStackParamList>;
type CustomerDetailRouteProp = RouteProp<RootStackParamList, 'CustomerDetail'>;

type BillFilter = 'ALL' | 'PAID' | 'UNPAID' | 'PARTIAL';

const PAYMENT_METHODS = [
  { label: 'Cash', value: 'CASH' },
  { label: 'UPI / QR', value: 'UPI' },
  { label: 'Bank Transfer (IMPS/NEFT)', value: 'BANK_TRANSFER' },
  { label: 'Cheque', value: 'CHEQUE' },
];

export const CustomerDetailScreen: React.FC = () => {
  const navigation = useNavigation<CustomerDetailNavProp>();
  const route = useRoute<CustomerDetailRouteProp>();
  const { customerId, customerName: initialName } = route.params;

  const { colors, isDark } = useTheme();
  const { currency, currencySymbol } = useSettings();
  const { currentStore } = useStore();
  const { showToast } = useToast();

  const [details, setDetails] = useState<any | null>(null);
  const [storeInfo, setStoreInfo] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [billFilter, setBillFilter] = useState<BillFilter>('ALL');

  // Statement modal
  const [showStatementModal, setShowStatementModal] = useState(false);
  const [statementMessage, setStatementMessage] = useState('');

  // Receive Payment Modal
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [payAmount, setPayAmount] = useState('');
  const [payMethod, setPayMethod] = useState('CASH');
  const [payNotes, setPayNotes] = useState('');
  const [submittingPayment, setSubmittingPayment] = useState(false);

  const loadDetails = useCallback(async () => {
    try {
      const [data, infoRes] = await Promise.all([
        customerApi.getCustomerDetails(customerId, billFilter),
        apiClient.get<any>('/stores/info').catch(() => null),
      ]);
      setDetails(data);
      if (infoRes) setStoreInfo(infoRes);
    } catch (err: any) {
      console.warn('Failed to load customer details:', err);
      showToast(err?.response?.data?.detail || 'Unable to load customer ledger details.', 'error');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [customerId, billFilter, showToast]);

  useEffect(() => {
    loadDetails();
  }, [loadDetails]);

  const onRefresh = () => {
    setRefreshing(true);
    loadDetails();
  };

  const handleCall = async () => {
    const res = await callPhoneNumber(details?.customer?.phone);
    if (!res.ok) {
      showToast(res.error || 'Customer phone number not available.', 'error');
    }
  };

  const handleShareStatement = () => {
    if (!details) return;
    const cust = details.customer || { name: initialName || 'Customer', balance: 0 };
    const rawM = details.metrics || details.summary || {};
    const bills = details.bills || [];
    const totalBilled = Number(rawM.total_billed ?? cust.total_bill_amount ?? 0);
    const totalPending = Number(rawM.total_due ?? rawM.total_pending ?? cust.pending_bill_amount ?? cust.balance ?? 0);
    const totalPaid = Number(rawM.total_paid ?? Math.max(0, totalBilled - totalPending));

    const shopName =
      storeInfo?.basic_store_info?.store_name?.trim() ||
      currentStore?.name?.trim() ||
      '';
    const shopPhone =
      storeInfo?.store_owner_details?.owner_phone?.trim() ||
      storeInfo?.business_details?.business_phone?.trim() ||
      '';

    const msg = buildStatementMessage({
      partyType: 'customer',
      partyName: cust.name || initialName || 'Customer',
      partyPhone: cust.phone || '',
      shopName,
      shopPhone,
      totalAmount: totalBilled,
      paidAmount: totalPaid,
      outstandingBalance: totalPending,
      currencySymbol,
      transactions: bills.map((b: any) => ({
        reference: b.invoice_number || `#${b.id}`,
        date: b.created_at || b.invoice_date || '',
        amount: Number(b.total_amount ?? b.grand_total ?? 0),
        paid: Number(b.paid_amount ?? 0),
        status: String(b.payment_status || 'UNPAID').toUpperCase(),
      })),
    });

    setStatementMessage(msg);
    setShowStatementModal(true);
  };

  const handleReceivePayment = async () => {
    const amt = parseFloat(payAmount);
    if (!amt || amt <= 0) {
      showToast('Please enter a valid payment amount.', 'error');
      return;
    }

    setSubmittingPayment(true);
    try {
      await customerApi.receivePayment(customerId, {
        amount: amt,
        payment_method: payMethod,
        notes: payNotes.trim() || undefined,
      });

      setShowPaymentModal(false);
      setPayAmount('');
      setPayNotes('');
      showToast(`Received ${formatCurrency(amt, currency)} from customer.`, 'success');
      loadDetails();
    } catch (err: any) {
      showToast(err.response?.data?.detail || err.message || 'Failed to record payment.', 'error');
    } finally {
      setSubmittingPayment(false);
    }
  };

  if (loading && !refreshing) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.background }}>
        <AppHeader title={initialName || 'Customer Ledger'} showBack />
        <View style={styles.centerBox}>
          <ActivityIndicator size="large" color="#F57C00" />
          <Text style={[styles.loadingText, { color: colors.textSecondary }]}>Loading customer records...</Text>
        </View>
      </View>
    );
  }

  const cust = details?.customer || { name: initialName || 'Customer', balance: 0 };
  const rawM = details?.metrics || details?.summary || {};
  const bills = details?.bills || [];
  const summ = {
    total_bills: rawM.total_bills ?? cust.total_bills_count ?? bills.length,
    total_billed: rawM.total_billed ?? cust.total_bill_amount ?? 0,
    total_paid: rawM.total_paid ?? 0,
    total_pending: rawM.total_due ?? rawM.total_pending ?? cust.pending_bill_amount ?? cust.balance ?? 0,
  };

  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      <AppHeader
        title={cust.name}
        showBack
        rightAction={
          <TouchableOpacity onPress={handleShareStatement} style={styles.shareBtn}>
            <AppIcon name="Share2" size={18} color="#F57C00" />
          </TouchableOpacity>
        }
      />

      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContainer}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={['#F57C00']} />
        }
      >
        {/* 1. Customer Profile Card */}
        <AppCard style={styles.profileCard}>
          <View style={styles.profileHeader}>
            <View style={styles.avatar}>
              <AppIcon name="Users" size={24} color="#F57C00" />
            </View>
            <View style={{ flex: 1, marginLeft: 12 }}>
              <Text style={styles.custName}>{cust.name}</Text>
              {cust.phone ? (
                <TouchableOpacity onPress={handleCall} style={styles.phoneClickRow}>
                  <AppIcon name="Phone" size={13} color="#F57C00" />
                  <Text style={styles.phoneClickText}>{cust.phone}</Text>
                </TouchableOpacity>
              ) : (
                <Text style={styles.noPhoneText}>No phone provided</Text>
              )}
              {cust.address ? (
                <Text style={styles.addressText}>{cust.address}</Text>
              ) : null}
            </View>
          </View>

          {/* Quick Actions Row */}
          <PartyActionBar
            onCall={handleCall}
            onStatement={handleShareStatement}
            onPayment={() => {
              setPayAmount(String(summ.total_pending || cust.balance || ''));
              setShowPaymentModal(true);
            }}
            paymentLabel="Receive Pay"
            hasPhone={Boolean(cust.phone)}
            isDark={isDark}
          />
        </AppCard>

        {/* 2. Summary Metrics */}
        <View style={styles.metricsGrid}>
          <AppCard style={styles.metricCard}>
            <Text style={styles.metricLabel}>TOTAL BILLS</Text>
            <Text style={styles.metricValue}>{summ.total_bills ?? bills.length}</Text>
          </AppCard>

          <AppCard style={styles.metricCard}>
            <Text style={styles.metricLabel}>TOTAL BILLED</Text>
            <Text style={styles.metricValue}>
              {formatCurrency(summ.total_billed, currency)}
            </Text>
          </AppCard>

          <AppCard style={styles.metricCard}>
            <Text style={styles.metricLabel}>TOTAL PAID</Text>
            <Text style={[styles.metricValue, { color: '#16A34A' }]}>
              {formatCurrency(summ.total_paid, currency)}
            </Text>
          </AppCard>

          <AppCard style={[styles.metricCard, { borderLeftWidth: 3, borderLeftColor: '#DC2626' }]}>
            <Text style={[styles.metricLabel, { color: '#DC2626' }]}>PENDING AMOUNT</Text>
            <Text style={[styles.metricValue, { color: '#DC2626' }]}>
              {formatCurrency(summ.total_pending ?? cust.balance ?? 0, currency)}
            </Text>
          </AppCard>
        </View>

        {/* 3. Bill Filter Tabs */}
        <View style={styles.filterTabs}>
          {(['ALL', 'UNPAID', 'PARTIAL', 'PAID'] as BillFilter[]).map((tab) => {
            const active = billFilter === tab;
            return (
              <TouchableOpacity
                key={tab}
                style={[styles.filterTab, active && styles.filterTabActive]}
                onPress={() => setBillFilter(tab)}
              >
                <Text style={[styles.filterTabText, active && styles.filterTabTextActive]}>
                  {tab === 'ALL'
                    ? 'All Bills'
                    : tab === 'UNPAID'
                    ? 'Unpaid'
                    : tab === 'PARTIAL'
                    ? 'Partial'
                    : 'Paid'}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>

        {/* 4. Bills List */}
        <Text style={styles.sectionTitle}>Invoices & Bills ({bills.length})</Text>

        {bills.length === 0 ? (
          <View style={styles.emptyBox}>
            <AppIcon name="Receipt" size={36} color="#CBD5E1" />
            <Text style={styles.emptyText}>No bills found in this filter.</Text>
          </View>
        ) : (
          bills.map((bill: any) => {
            const status = String(bill.payment_status || 'PAID').toUpperCase();
            const totalAmt = Number(bill.grand_total ?? bill.total_amount ?? 0);
            const paidAmt = Number(bill.paid_amount ?? (status === 'PAID' ? totalAmt : 0));
            const remAmt = Number(bill.remaining_amount ?? Math.max(0, totalAmt - paidAmt));
            return (
              <TouchableOpacity
                key={bill.id}
                activeOpacity={0.8}
                onPress={() => navigation.navigate('Invoice', { invoiceId: bill.id })}
              >
                <AppCard style={styles.billCard}>
                  <View style={styles.billHeader}>
                    <View>
                      <Text style={styles.billNumber}>{bill.invoice_code || bill.invoice_number || `INV-${bill.id}`}</Text>
                      <Text style={styles.billDate}>
                        {formatDate(bill.created_at || bill.invoice_date || '')}
                      </Text>
                    </View>
                    <View
                      style={[
                        styles.statusPill,
                        status === 'PAID'
                          ? styles.statusPaid
                          : status === 'PARTIAL'
                          ? styles.statusPartial
                          : styles.statusUnpaid,
                      ]}
                    >
                      <Text
                        style={[
                          styles.statusText,
                          status === 'PAID'
                            ? styles.statusTextPaid
                            : status === 'PARTIAL'
                            ? styles.statusTextPartial
                            : styles.statusTextUnpaid,
                        ]}
                      >
                        {status}
                      </Text>
                    </View>
                  </View>

                  <View style={styles.billBody}>
                    <View style={styles.billMetaCol}>
                      <Text style={styles.metaLabel}>Bill Amount</Text>
                      <Text style={styles.metaVal}>{formatCurrency(totalAmt, currency)}</Text>
                    </View>
                    <View style={styles.billMetaCol}>
                      <Text style={styles.metaLabel}>Paid Amount</Text>
                      <Text style={[styles.metaVal, { color: '#16A34A' }]}>
                        {formatCurrency(paidAmt, currency)}
                      </Text>
                    </View>
                    <View style={[styles.billMetaCol, { alignItems: 'flex-end' }]}>
                      <Text style={styles.metaLabel}>Pending Due</Text>
                      <Text
                        style={[
                          styles.metaVal,
                          remAmt > 0 && { color: '#DC2626' },
                        ]}
                      >
                        {formatCurrency(remAmt, currency)}
                      </Text>
                    </View>
                  </View>
                </AppCard>
              </TouchableOpacity>
            );
          })
        )}
      </ScrollView>

      {/* Receive Payment Modal */}
      <Modal visible={showPaymentModal} transparent animationType="slide">
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <Text style={styles.modalTitle}>Receive Customer Payment</Text>
            <Text style={styles.modalSub}>
              Receiving payment from {cust.name} will be credited to ledger.
            </Text>

            <View style={styles.balanceReminderBox}>
              <Text style={styles.balanceReminderLabel}>Outstanding Balance:</Text>
              <Text style={styles.balanceReminderVal}>
                {formatCurrency(summ.total_pending ?? cust.balance ?? 0, currency)}
              </Text>
            </View>

            <AppInput
              label={`Amount to Receive (${currencySymbol}) *`}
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
              label="Notes / Reference (Optional)"
              placeholder="e.g. Paid via GooglePay UPI ref 12345"
              value={payNotes}
              onChangeText={setPayNotes}
            />

            <View style={styles.modalActions}>
              <AppButton
                title="Cancel"
                variant="outline"
                onPress={() => setShowPaymentModal(false)}
                style={{ flex: 1, marginRight: 8 }}
              />
              <AppButton
                title="Confirm Payment"
                onPress={handleReceivePayment}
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
        partyName={cust.name || initialName || 'Customer'}
        partyType="customer"
        phone={cust.phone || ''}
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
    backgroundColor: '#F8F9FC',
    borderWidth: 1,
    borderColor: '#FFE0B2',
    alignItems: 'center',
    justifyContent: 'center',
  },
  custName: {
    fontSize: 18,
    fontWeight: '800',
    color: '#222222',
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
  noPhoneText: {
    fontSize: 12,
    color: '#94A3B8',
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
  sectionTitle: {
    fontSize: 15,
    fontWeight: '700',
    color: '#222222',
    marginBottom: 10,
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
  billCard: {
    marginBottom: 10,
    padding: 12,
  },
  billHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 8,
  },
  billNumber: {
    fontSize: 14,
    fontWeight: '700',
    color: '#1E293B',
  },
  billDate: {
    fontSize: 11,
    color: '#64748B',
    marginTop: 2,
  },
  statusPill: {
    paddingVertical: 3,
    paddingHorizontal: 8,
    borderRadius: 4,
  },
  statusPaid: {
    backgroundColor: '#DCFCE7',
  },
  statusPartial: {
    backgroundColor: '#FEF3C7',
  },
  statusUnpaid: {
    backgroundColor: '#FEE2E2',
  },
  statusText: {
    fontSize: 10,
    fontWeight: '800',
  },
  statusTextPaid: {
    color: '#166534',
  },
  statusTextPartial: {
    color: '#B45309',
  },
  statusTextUnpaid: {
    color: '#991B1B',
  },
  billBody: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    borderTopWidth: 1,
    borderTopColor: '#F1F5F9',
    paddingTop: 8,
  },
  billMetaCol: {
    flex: 1,
  },
  metaLabel: {
    fontSize: 10,
    color: '#94A3B8',
  },
  metaVal: {
    fontSize: 13,
    fontWeight: '700',
    color: '#1E293B',
    marginTop: 2,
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

export default CustomerDetailScreen;
