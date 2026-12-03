import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  RefreshControl,
  TextInput,
  TouchableOpacity,
  ActivityIndicator,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { useFocusEffect } from '../grocery_components/hooks/useFocusEffect';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { RootStackParamList } from '../../../navigation/types';
import { useTheme } from '../grocery_components/hooks/useTheme';
import { salesService } from '../grocery_components/services';
import { Sale } from '../../../api/types';
import AppHeader from '../grocery_components/components/layout/AppHeader';
import AppCard from '../grocery_components/components/common/AppCard';
import Badge from '../grocery_components/components/common/Badge';
import EmptyState from '../grocery_components/components/common/EmptyState';
import {
  ReceiptIcon,
  ShoppingCartIcon,
  ClockIcon,
  UserIcon,
  PhoneIcon,
  SearchIcon,
  CloseIcon,
} from '../grocery_components/components/branding/Icons';
import { formatCurrency, formatDateTime } from '../grocery_components/utils/formatters';

// Billing Module
import {
  BillDateFilterBar,
  BillReceiptModal,
  BillDateFilter,
} from '../grocery_components/components/billing';

type SalesNavProp = NativeStackNavigationProp<RootStackParamList>;

const formatDateYMD = (date: Date): string => {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
};

export const SalesListScreen: React.FC = () => {
  const navigation = useNavigation<SalesNavProp>();
  const { colors, brandColors } = useTheme();

  const todayStr = useMemo(() => formatDateYMD(new Date()), []);

  // Default to showing recent bills across the last 2 weeks
  const [dateFilter, setDateFilter] = useState<BillDateFilter>({
    type: 'all',
    label: 'All',
  });

  const [sales, setSales] = useState<Sale[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [search, setSearch] = useState('');

  // Selected Sale for thermal receipt modal
  const [selectedSaleForReceipt, setSelectedSaleForReceipt] = useState<Sale | null>(null);

  const openReceiptModal = useCallback(async (sale: Sale) => {
    setSelectedSaleForReceipt(sale);
    if (!sale.items || sale.items.length === 0) {
      try {
        const detailed = await salesService.getSaleDetail(sale.id);
        if (detailed) setSelectedSaleForReceipt(detailed);
      } catch {
        // Keep summary sale visible
      }
    }
  }, []);

  const fetchSales = useCallback(async (filter: BillDateFilter) => {
    try {
      setLoadError(null);
      const params: any = { limit: 100 };

      if (filter.type === 'today' || filter.type === 'yesterday' || filter.type === 'custom') {
        if (filter.dateStr) {
          params.date = filter.dateStr;
        }
      } else if (filter.type === 'week') {
        if (filter.startDateStr && filter.endDateStr) {
          params.start_date = filter.startDateStr;
          params.end_date = filter.endDateStr;
        }
      }
      // 'all' does not pass date params

      const data = await salesService.getSales(params);
      setSales(data || []);
    } catch (err: any) {
      console.warn('Failed to fetch sales list:', err);
      setLoadError(err?.message || 'Unable to load bills. Please try again.');
      setSales([]);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      fetchSales(dateFilter);
    }, [dateFilter, fetchSales])
  );

  const onRefresh = () => {
    setRefreshing(true);
    fetchSales(dateFilter);
  };

  const handleFilterChange = (newFilter: BillDateFilter) => {
    setDateFilter(newFilter);
  };

  // Filter by search query (Invoice #, Customer Name, Customer Phone)
  const filteredSales = useMemo(() => {
    if (!search.trim()) return sales;
    const q = search.trim().toLowerCase();
    return sales.filter((s) => {
      const inv = String(s.invoice_number || '').toLowerCase();
      const cname = String(s.customer_name || '').toLowerCase();
      const cphone = String(s.customer_phone || '').toLowerCase();
      return inv.includes(q) || cname.includes(q) || cphone.includes(q);
    });
  }, [sales, search]);

  // Aggregate stats for current list
  const summaryStats = useMemo(() => {
    const count = filteredSales.length;
    const totalAmount = filteredSales.reduce((acc, s) => acc + Number(s.total_amount || 0), 0);
    return { count, totalAmount };
  }, [filteredSales]);

  const renderPaymentBadge = (sale: Sale) => {
    const method = sale.payment_method?.toUpperCase();
    let label = sale.payment_method || 'CASH';
    let variant: 'primary' | 'success' | 'warning' | 'info' = 'info';

    if (method === 'DEBIT_CUSTOMER') {
      label = 'Khata / Debit';
      variant = 'warning';
    } else if (method === 'UPI') {
      label = 'UPI';
      variant = 'primary';
    } else if (method === 'CASH') {
      label = 'Cash';
      variant = 'success';
    } else if (method === 'BANK_TRANSFER' || method === 'CARD') {
      label = 'Bank';
      variant = 'info';
    }

    return <Badge label={label} variant={variant} style={{ paddingHorizontal: 6 }} />;
  };

  const renderSaleItem = ({ item }: { item: Sale }) => {
    const statusUpper = String(item.payment_status || 'UNPAID').toUpperCase();
    const isPaid = statusUpper === 'PAID';
    const isDebit =
      String(item.payment_method || '').toUpperCase() === 'DEBIT_CUSTOMER' ||
      String(item.payment_method || '').toUpperCase() === 'KHATA' ||
      Boolean(item.balance_amount && item.balance_amount > 0);

    return (
      <AppCard
        style={styles.saleCard}
        onPress={() => openReceiptModal(item)}
      >
        {/* Top: Invoice # and Date */}
        <View style={styles.cardHeader}>
          <View style={{ flex: 1 }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
              <Text style={[styles.invoiceNo, { color: colors.textPrimary }]}>
                #{item.invoice_number}
              </Text>
              {isPaid ? (
                <Badge label="PAID" variant="success" style={{ paddingHorizontal: 5 }} />
              ) : isDebit ? (
                <Badge label="DEBIT" variant="warning" style={{ paddingHorizontal: 5 }} />
              ) : (
                <Badge label={statusUpper} variant="warning" style={{ paddingHorizontal: 5 }} />
              )}
            </View>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4, marginTop: 4 }}>
              <ClockIcon size={12} color={colors.textMuted} />
              <Text style={[styles.dateText, { color: colors.textMuted }]}>
                {formatDateTime(item.created_at || item.sale_date)}
              </Text>
            </View>
          </View>

          <View style={{ alignItems: 'flex-end' }}>
            <Text style={[styles.totalAmount, { color: brandColors.primary }]}>
              {formatCurrency(item.total_amount)}
            </Text>
            {item.discount_amount && item.discount_amount > 0 ? (
              <Text style={{ color: brandColors.success, fontSize: 10, fontWeight: '700' }}>
                Saved {formatCurrency(item.discount_amount)}
              </Text>
            ) : null}
          </View>
        </View>

        <View style={[styles.cardDivider, { backgroundColor: colors.borderLight }]} />

        {/* Bottom: Customer & Payment Method */}
        <View style={styles.cardFooter}>
          <View style={{ flex: 1 }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}>
              <UserIcon size={13} color={colors.textSecondary} />
              <Text style={[styles.customerText, { color: colors.textPrimary }]} numberOfLines={1}>
                {item.customer_name || 'Walk-in Customer'}
              </Text>
            </View>
            {item.customer_phone ? (
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4, marginTop: 2 }}>
                <PhoneIcon size={12} color={colors.textMuted} />
                <Text style={[styles.phoneText, { color: colors.textMuted }]}>
                  {item.customer_phone}
                </Text>
              </View>
            ) : null}
          </View>

          <View style={styles.footerRight}>
            {renderPaymentBadge(item)}
            <TouchableOpacity
              style={[styles.receiptBtn, { backgroundColor: colors.surfaceSubtle }]}
              onPress={() => openReceiptModal(item)}
            >
              <ReceiptIcon size={12} color={brandColors.primary} />
              <Text style={{ fontSize: 11, color: brandColors.primary, fontWeight: '700', marginLeft: 4 }}>
                View Bill
              </Text>
            </TouchableOpacity>
          </View>
        </View>
      </AppCard>
    );
  };

  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      <AppHeader
        title="View Bills"
        showBack
        onBack={() => navigation.goBack()}
        rightAction={
          <TouchableOpacity
            onPress={() => navigation.navigate('PosBilling')}
            style={{
              width: 38,
              height: 38,
              borderRadius: 12,
              backgroundColor: brandColors.lightOrange,
              alignItems: 'center',
              justifyContent: 'center',
            }}
            activeOpacity={0.8}
          >
            <ShoppingCartIcon size={18} color={brandColors.primaryOrange} />
          </TouchableOpacity>
        }
      />

      {/* Date Filter Bar: Today (default), Yesterday, Week, Custom Date, All */}
      <BillDateFilterBar
        currentFilter={dateFilter}
        onSelectFilter={handleFilterChange}
        summary={summaryStats}
      />

      {/* Search Bar for Live Filtering */}
      <View style={[styles.searchContainer, { backgroundColor: colors.surface }]}>
        <View
          style={[
            styles.searchBar,
            { backgroundColor: colors.surfaceSubtle, borderColor: colors.border },
          ]}
        >
          <SearchIcon size={15} color={colors.textMuted} />
          <TextInput
            style={[styles.searchInput, { color: colors.textPrimary, marginLeft: 6 }]}
            placeholder="Search invoice number, customer name, phone..."
            placeholderTextColor={colors.textMuted}
            value={search}
            onChangeText={setSearch}
          />
          {search ? (
            <TouchableOpacity onPress={() => setSearch('')}>
              <CloseIcon size={14} color={colors.textMuted} />
            </TouchableOpacity>
          ) : null}
        </View>
      </View>

      {/* Main List */}
      {loading ? (
        <View style={styles.loadingContainer}>
          <ActivityIndicator color={brandColors.primary} size="large" />
          <Text style={{ color: colors.textMuted, fontSize: 13, marginTop: 12 }}>
            Loading bills for {dateFilter.label}...
          </Text>
        </View>
      ) : filteredSales.length === 0 ? (
        <EmptyState
          icon={<ReceiptIcon size={36} color={brandColors.primary} />}
          title={loadError ? 'Failed to Load Bills' : `No Bills Found for ${dateFilter.label}`}
          description={
            loadError
              ? loadError
              : dateFilter.type === 'today'
              ? 'No bills have been created yet today. Create your first invoice using the Make Bill terminal.'
              : `There are no recorded bills for ${dateFilter.label}. Try selecting another date or viewing all bills.`
          }
          actionTitle={loadError ? 'Retry' : dateFilter.type === 'today' ? 'Make First Bill Today' : 'Show All Bills'}
          onAction={() => {
            if (loadError) {
              onRefresh();
            } else if (dateFilter.type === 'today') {
              navigation.navigate('PosBilling');
            } else {
              setDateFilter({ type: 'all', label: 'All Bills' });
            }
          }}
        />
      ) : (
        <FlatList
          data={filteredSales}
          keyExtractor={(item) => String(item.id)}
          renderItem={renderSaleItem}
          initialNumToRender={10}
          maxToRenderPerBatch={10}
          windowSize={7}
          removeClippedSubviews={true}
          contentContainerStyle={styles.listContent}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              colors={[brandColors.primary]}
            />
          }
        />
      )}

      {/* Full Thermal Invoice Receipt Modal */}
      <BillReceiptModal
        visible={Boolean(selectedSaleForReceipt)}
        sale={selectedSaleForReceipt}
        onClose={() => setSelectedSaleForReceipt(null)}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  searchContainer: {
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  searchBar: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 10,
    borderWidth: 1,
    gap: 8,
  },
  searchInput: {
    flex: 1,
    fontSize: 13,
    padding: 0,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 32,
  },
  listContent: {
    padding: 14,
    paddingBottom: 36,
  },
  saleCard: {
    padding: 14,
    marginBottom: 10,
    borderRadius: 12,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  invoiceNo: {
    fontSize: 15,
    fontWeight: '800',
  },
  dateText: {
    fontSize: 11,
    marginTop: 3,
  },
  totalAmount: {
    fontSize: 18,
    fontWeight: '900',
  },
  cardDivider: {
    height: 1,
    marginVertical: 10,
  },
  cardFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  customerText: {
    fontSize: 13,
    fontWeight: '700',
  },
  phoneText: {
    fontSize: 11,
    marginTop: 2,
  },
  footerRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  receiptBtn: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 8,
  },
});

export default SalesListScreen;
