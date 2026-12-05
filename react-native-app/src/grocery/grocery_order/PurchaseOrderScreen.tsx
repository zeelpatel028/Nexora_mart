import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  FlatList,
  StyleSheet,
  Alert,
  TouchableOpacity,
  RefreshControl,
  TextInput,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { useFocusEffect } from '../grocery_components/hooks/useFocusEffect';
import { Colors } from '../grocery_components/utils/themeColors';
import { useTheme } from '../grocery_components/hooks/useTheme';
import AppHeader from '../grocery_components/components/layout/AppHeader';
import AppCard from '../grocery_components/components/common/AppCard';
import AppButton from '../grocery_components/components/common/AppButton';
import AppInput from '../grocery_components/components/common/AppInput';
import AppDropdown from '../grocery_components/components/common/AppDropdown';
import SearchDropdown, { SearchDropdownItem } from '../grocery_components/components/common/SearchDropdown';
import AppModal from '../grocery_components/components/common/AppModal';
import AppIcon from '../grocery_components/components/icons/AppIcon';
import OrderCardSkeleton from '../grocery_components/components/skeletons/OrderCardSkeleton';
import EmptyState from '../grocery_components/components/common/EmptyState';
import CalendarDatePicker from '../../components/common/CalendarDatePicker';
import purchaseOrderApi from '../grocery_components/services/purchaseOrderApi';
import storePrefixApi from '../grocery_components/services/storePrefixApi';
import supplierApi from '../grocery_components/services/supplierApi';
import productService from '../grocery_components/services/productService';
import { formatCurrency, formatDate } from '../grocery_components/utils/formatters';

const PAYMENT_METHODS = [
  { label: 'Bank Transfer (IMPS/NEFT)', value: 'BANK_TRANSFER' },
  { label: 'UPI / QR', value: 'UPI' },
  { label: 'Cash', value: 'CASH' },
  { label: 'Cheque', value: 'CHEQUE' },
];

export const PurchaseOrderScreen: React.FC = () => {
  const navigation = useNavigation<any>();
  const { colors, brandColors } = useTheme();

  // State
  const [orders, setOrders] = useState<any[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'PLACED' | 'RECEIVED' | 'UNPAID'>('ALL');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // Dropdown options
  const [suppliers, setSuppliers] = useState<SearchDropdownItem[]>([]);
  const [products, setProducts] = useState<SearchDropdownItem[]>([]);

  // Add Order Modal State
  const [addOrderModal, setAddOrderModal] = useState(false);
  const [orderId, setOrderId] = useState('TM_ORD_0001');
  const [selectedSupplier, setSelectedSupplier] = useState<SearchDropdownItem | null>(null);
  const [selectedProduct, setSelectedProduct] = useState<SearchDropdownItem | null>(null);
  const [quantity, setQuantity] = useState('10');
  const [purchaseUnit, setPurchaseUnit] = useState('Piece');
  const [purchasePrice, setPurchasePrice] = useState('0');
  const [expectedDate, setExpectedDate] = useState('3 Days');
  const [placingOrder, setPlacingOrder] = useState(false);

  // Receive Order Modal State
  const [receiveModal, setReceiveModal] = useState(false);
  const [activeOrder, setActiveOrder] = useState<any | null>(null);
  const [receivedQty, setReceivedQty] = useState('');
  const [batchNumber, setBatchNumber] = useState('');
  const [expiryDate, setExpiryDate] = useState('');
  const [receivingOrder, setReceivingOrder] = useState(false);

  // Pay Modal State
  const [payModal, setPayModal] = useState(false);
  const [payAmount, setPayAmount] = useState('');
  const [payMethod, setPayMethod] = useState('CASH');
  const [payingOrder, setPayingOrder] = useState(false);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      const [orderRes, suppRes, prodItems, prefixRes] = await Promise.all([
        purchaseOrderApi.listOrders().catch(() => ({ items: [] })),
        supplierApi.listSuppliers({ limit: 100 }).catch(() => []),
        productService.getProducts({ limit: 100 }).catch(() => []),
        storePrefixApi.previewNextId('order').catch(() => ({ next_id: 'TM_ORD_0001' })),
      ]);

      setOrders(orderRes?.items || []);

      const mappedSuppliers = (suppRes || []).map((s: any) => ({
        id: s.id,
        title: s.store_name || s.company_name || s.seller_name || s.name,
        subtitle: s.seller_name ? `${s.seller_name} • ${s.phone || ''}` : s.phone || 'Supplier',
      }));
      setSuppliers(mappedSuppliers);

      const mappedProducts = (prodItems || []).map((p: any) => ({
        id: p.id,
        title: p.name || p.product_name,
        subtitle: `Stock: ${p.available_stock ?? p.current_stock ?? 0} ${p.unit || 'pcs'} | Cost: ₹${p.purchase_price_with_tax ?? p.purchase_price ?? 0}`,
        extra: p,
      }));
      setProducts(mappedProducts);

      if (prefixRes?.next_id) {
        setOrderId(prefixRes.next_id);
      }
    } catch (e) {
      console.warn('Failed to load purchase orders:', e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      loadData();
    }, [loadData])
  );

  const filteredOrders = useMemo(() => {
    return orders.filter((o) => {
      const st = String(o.order_status || o.status || '').toUpperCase();
      const pst = String(o.payment_status || '').toUpperCase();
      if (statusFilter === 'PLACED' && st === 'RECEIVED') return false;
      if (statusFilter === 'RECEIVED' && st !== 'RECEIVED') return false;
      if (statusFilter === 'UNPAID' && pst === 'PAID') return false;
      if (searchQuery.trim()) {
        const q = searchQuery.trim().toLowerCase();
        const text = `${o.order_number || ''} ${o.supplier_name || ''} ${o.product_name || ''}`.toLowerCase();
        if (!text.includes(q)) return false;
      }
      return true;
    });
  }, [orders, statusFilter, searchQuery]);

  const totalPurchaseVal = useMemo(
    () => orders.reduce((s, o) => s + Number(o.total_amount || 0), 0),
    [orders]
  );
  const totalPayableDue = useMemo(
    () =>
      orders.reduce(
        (s, o) =>
          String(o.payment_status || '').toLowerCase() === 'paid'
            ? s
            : s + Math.max(0, Number(o.total_amount || 0) - Number(o.paid_amount || 0)),
        0
      ),
    [orders]
  );

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  // When a product is picked in Add Order, auto-populate current purchase price and unit
  const handleSelectProduct = (item: SearchDropdownItem) => {
    setSelectedProduct(item);
    if (item.extra) {
      setPurchasePrice(String(item.extra.purchase_price || 0));
      setPurchaseUnit(item.extra.unit || 'Piece');
    }
  };

  // Calculation for Add Order
  const parsedQty = parseFloat(quantity) || 0;
  const parsedPrice = parseFloat(purchasePrice) || 0;
  const calculatedTotal = parsedQty * parsedPrice;

  // Place Order
  const handlePlaceOrder = async () => {
    if (!selectedSupplier) {
      Alert.alert('Validation', 'Please select a supplier.');
      return;
    }
    if (!selectedProduct) {
      Alert.alert('Validation', 'Please select a product.');
      return;
    }
    if (parsedQty <= 0) {
      Alert.alert('Validation', 'Quantity must be greater than zero.');
      return;
    }

    try {
      setPlacingOrder(true);
      await purchaseOrderApi.placeOrder({
        supplier_id: Number(selectedSupplier.id),
        product_id: String(selectedProduct.id),
        qty: parsedQty,
        unit: purchaseUnit,
        purchase_price: parsedPrice,
        expected_delivery_date: expectedDate.trim() || undefined,
      });

      Alert.alert('Order Placed', `Purchase Order ${orderId} placed successfully. Stock will increase upon receipt.`);
      setAddOrderModal(false);
      setSelectedProduct(null);
      setSelectedSupplier(null);
      setQuantity('10');
      loadData();
    } catch (e: any) {
      Alert.alert('Error', e?.response?.data?.detail || e?.message || 'Failed to place purchase order.');
    } finally {
      setPlacingOrder(false);
    }
  };

  // Open Receive Modal
  const openReceiveModal = (order: any) => {
    setActiveOrder(order);
    setReceivedQty(String(order.quantity || 1));
    setBatchNumber(`LOT-${order.order_number}`);
    setReceiveModal(true);
  };

  // Confirm Order Receipt
  const handleConfirmReceive = async () => {
    if (!activeOrder) return;
    const rQty = parseFloat(receivedQty);
    if (isNaN(rQty) || rQty <= 0) {
      Alert.alert('Validation', 'Please enter a valid received quantity.');
      return;
    }
    if (activeOrder.expiry_alert_enabled && !expiryDate.trim()) {
      Alert.alert('Expiry Required', 'This product has Expiry Alert enabled. Please enter an expiry date (YYYY-MM-DD).');
      return;
    }

    try {
      setReceivingOrder(true);
      await purchaseOrderApi.receiveOrder(activeOrder.id, {
        received_quantity: rQty,
        batch_number: batchNumber.trim() || undefined,
        expiry_date: expiryDate.trim() || undefined,
      });

      Alert.alert('Success', `Order ${activeOrder.order_number} received! Product inventory and new batch recorded.`);
      setReceiveModal(false);
      setActiveOrder(null);
      setExpiryDate('');
      loadData();
    } catch (e: any) {
      Alert.alert('Error', e?.response?.data?.detail || e?.message || 'Failed to receive order.');
    } finally {
      setReceivingOrder(false);
    }
  };

  // Open Pay Modal
  const openPayModal = (order: any) => {
    setActiveOrder(order);
    const balance = Math.max(0, (order.total_amount || 0) - (order.paid_amount || 0));
    setPayAmount(String(balance));
    setPayModal(true);
  };

  // Confirm Payment
  const handleConfirmPay = async () => {
    if (!activeOrder) return;
    const amt = parseFloat(payAmount);
    if (isNaN(amt) || amt <= 0) {
      Alert.alert('Validation', 'Please enter a valid payment amount.');
      return;
    }

    try {
      setPayingOrder(true);
      await purchaseOrderApi.payOrder(activeOrder.id, {
        amount: amt,
        payment_method: payMethod,
      });

      Alert.alert('Payment Recorded', `Payment of ${formatCurrency(amt)} recorded. Supplier ledger updated.`);
      setPayModal(false);
      setActiveOrder(null);
      loadData();
    } catch (e: any) {
      Alert.alert('Error', e?.response?.data?.detail || e?.message || 'Failed to process payment.');
    } finally {
      setPayingOrder(false);
    }
  };

  const renderOrderCard = ({ item }: { item: any }) => {
    const isReceived = String(item.order_status || item.status || '').toLowerCase() === 'received';
    const isPaid = String(item.payment_status || '').toLowerCase() === 'paid';
    const pendingBalance = isPaid ? 0 : Math.max(0, (item.total_amount || 0) - (item.paid_amount || 0));

    return (
      <AppCard style={styles.orderCard}>
        {/* Header: Order ID & Status Badge */}
        <View style={styles.cardHeader}>
          <View>
            <Text style={styles.orderId}>{item.order_number}</Text>
            <Text style={styles.orderDate}>{formatDate(item.created_at)}</Text>
          </View>
          <View style={styles.badgeRow}>
            <View style={[styles.statusBadge, isReceived ? styles.badgeSuccess : styles.badgeWarning]}>
              <Text style={[styles.badgeText, isReceived ? styles.badgeTextSuccess : styles.badgeTextWarning]}>
                {item.order_status}
              </Text>
            </View>
            <View style={[styles.statusBadge, isPaid ? styles.badgeSuccess : styles.badgeInfo]}>
              <Text style={[styles.badgeText, isPaid ? styles.badgeTextSuccess : styles.badgeTextInfo]}>
                {item.payment_status}
              </Text>
            </View>
          </View>
        </View>

        {/* Supplier & Product Info */}
        <View style={styles.cardBody}>
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Supplier:</Text>
            <Text style={styles.infoValue}>{item.supplier_name}</Text>
          </View>
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Product:</Text>
            <Text style={styles.infoValue}>{item.product_name}</Text>
          </View>
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Quantity:</Text>
            <Text style={styles.infoValue}>{item.quantity} Units</Text>
          </View>
          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Total Amount:</Text>
            <Text style={styles.totalValue}>{formatCurrency(item.total_amount)}</Text>
          </View>
          {pendingBalance > 0 ? (
            <View style={styles.infoRow}>
              <Text style={styles.infoLabel}>Pending Balance:</Text>
              <Text style={styles.pendingValue}>{formatCurrency(pendingBalance)}</Text>
            </View>
          ) : null}
        </View>

        {/* Actions Footer */}
        <View style={styles.cardFooter}>
          {!isReceived ? (
            <TouchableOpacity
              style={styles.receiveBtn}
              onPress={() => openReceiveModal(item)}
            >
              <AppIcon name="check" size={16} color="#FFFFFF" />
              <Text style={styles.receiveBtnText}>Receive Order</Text>
            </TouchableOpacity>
          ) : null}

          {pendingBalance > 0 ? (
            <TouchableOpacity
              style={styles.payBtn}
              onPress={() => openPayModal(item)}
            >
              <AppIcon name="rupee" size={16} color={Colors.primaryOrange} />
              <Text style={styles.payBtnText}>Pay Supplier</Text>
            </TouchableOpacity>
          ) : (
            <View style={styles.settledBadge}>
              <Text style={styles.settledText}>Fully Paid</Text>
            </View>
          )}
        </View>
      </AppCard>
    );
  };

  return (
    <View style={[styles.screen, { backgroundColor: colors.background }]}>
      <AppHeader
        title="Purchase & Orders"
        showBack
        onBack={() => navigation.goBack()}
        rightAction={
          <TouchableOpacity
            style={styles.addHeaderBtn}
            onPress={() => setAddOrderModal(true)}
          >
            <AppIcon name="plus" size={18} color="#FFFFFF" />
            <Text style={styles.addHeaderBtnText}>New Order</Text>
          </TouchableOpacity>
        }
      />

      {/* Summary & Filter Controls */}
      <View style={{ paddingHorizontal: 14, paddingTop: 10 }}>
        <View style={{ flexDirection: 'row', gap: 8, marginBottom: 10 }}>
          <View style={{ flex: 1, backgroundColor: colors.cardBg, borderWidth: 1, borderColor: colors.cardBorder, borderRadius: 12, padding: 10 }}>
            <Text style={{ fontSize: 10, fontWeight: '700', color: colors.textMuted }}>TOTAL ORDERS</Text>
            <Text style={{ fontSize: 16, fontWeight: '800', color: colors.textPrimary, marginTop: 2 }}>{orders.length}</Text>
          </View>
          <View style={{ flex: 1.3, backgroundColor: colors.cardBg, borderWidth: 1, borderColor: colors.cardBorder, borderRadius: 12, padding: 10 }}>
            <Text style={{ fontSize: 10, fontWeight: '700', color: colors.textMuted }}>PURCHASE VALUE</Text>
            <Text style={{ fontSize: 15, fontWeight: '800', color: brandColors.primaryOrange, marginTop: 2 }}>{formatCurrency(totalPurchaseVal)}</Text>
          </View>
          <View style={{ flex: 1.2, backgroundColor: colors.cardBg, borderWidth: 1, borderColor: colors.cardBorder, borderRadius: 12, padding: 10 }}>
            <Text style={{ fontSize: 10, fontWeight: '700', color: '#DC2626' }}>PENDING PAY</Text>
            <Text style={{ fontSize: 15, fontWeight: '800', color: '#DC2626', marginTop: 2 }}>{formatCurrency(totalPayableDue)}</Text>
          </View>
        </View>

        <View style={{ flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, borderRadius: 12, paddingHorizontal: 10, marginBottom: 8 }}>
          <AppIcon name="search" size={16} color={colors.textSecondary} />
          <TextInput
            style={{ flex: 1, height: 38, marginLeft: 8, color: colors.textPrimary, fontSize: 13 }}
            placeholder="Search order ID, supplier, or product..."
            placeholderTextColor={colors.textMuted}
            value={searchQuery}
            onChangeText={setSearchQuery}
          />
        </View>

        <View style={{ flexDirection: 'row', gap: 8, marginBottom: 6 }}>
          {(['ALL', 'PLACED', 'RECEIVED', 'UNPAID'] as const).map((tab) => {
            const active = statusFilter === tab;
            return (
              <TouchableOpacity
                key={tab}
                onPress={() => setStatusFilter(tab)}
                style={{
                  paddingHorizontal: 12,
                  paddingVertical: 6,
                  borderRadius: 16,
                  backgroundColor: active ? brandColors.primaryOrange : colors.cardBg,
                  borderWidth: 1,
                  borderColor: active ? brandColors.primaryOrange : colors.border,
                }}
              >
                <Text style={{ fontSize: 12, fontWeight: '700', color: active ? '#FFFFFF' : colors.textSecondary }}>
                  {tab === 'ALL' ? 'All' : tab === 'PLACED' ? 'Placed' : tab === 'RECEIVED' ? 'Received' : 'Unpaid'}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>
      </View>

      <View style={styles.container}>
        {loading ? (
          <View style={styles.skeletonContainer}>
            <OrderCardSkeleton />
            <OrderCardSkeleton />
            <OrderCardSkeleton />
          </View>
        ) : (
          <FlatList
            data={filteredOrders}
            keyExtractor={(item) => String(item.id)}
            renderItem={renderOrderCard}
            contentContainerStyle={styles.listContent}
            refreshControl={
              <RefreshControl
                refreshing={refreshing}
                onRefresh={onRefresh}
                colors={[Colors.primaryOrange]}
              />
            }
            ListEmptyComponent={
              <EmptyState
                icon="orders"
                title="No Purchase Orders Yet"
                message="Place an order to restock your store inventory from suppliers."
                actionLabel="+ Create Purchase Order"
                onAction={() => setAddOrderModal(true)}
              />
            }
          />
        )}
      </View>

      {/* Add Purchase Order Modal */}
      <AppModal
        visible={addOrderModal}
        onClose={() => setAddOrderModal(false)}
        title="Place Purchase Order"
        footer={
          <AppButton
            title="Place Order"
            onPress={handlePlaceOrder}
            loading={placingOrder}
            icon={<AppIcon name="orders" size={18} color="#FFFFFF" />}
          />
        }
      >
        {/* Order ID */}
        <View style={styles.readOnlyRow}>
          <Text style={styles.readOnlyLabel}>Order ID (Auto):</Text>
          <Text style={styles.readOnlyVal}>{orderId}</Text>
        </View>

        {/* Select Seller / Supplier */}
        <SearchDropdown
          label="Select Seller / Supplier"
          items={suppliers}
          selectedItem={selectedSupplier}
          onSelect={setSelectedSupplier}
          placeholder="Choose supplier..."
          required
        />

        {/* Select Product */}
        <SearchDropdown
          label="Select Product"
          items={products}
          selectedItem={selectedProduct}
          onSelect={handleSelectProduct}
          placeholder="Choose product from your store..."
          required
        />

        {/* Quantity & Unit Row */}
        <View style={styles.twoCol}>
          <View style={styles.col}>
            <AppInput
              label="Quantity"
              keyboardType="numeric"
              value={quantity}
              onChangeText={setQuantity}
              required
            />
          </View>
          <View style={styles.col}>
            <AppInput
              label="Purchase Unit"
              value={purchaseUnit}
              onChangeText={setPurchaseUnit}
            />
          </View>
        </View>

        {/* Purchase Price (Editable per order without altering master catalog price) */}
        <AppInput
          label="Purchase Price per Unit (with Tax)"
          keyboardType="numeric"
          value={purchasePrice}
          onChangeText={setPurchasePrice}
          leftIcon={<Text style={styles.rupeePrefix}>₹</Text>}
          required
        />
        <Text style={styles.noteText}>
          * Editing the purchase price here will NOT alter the master product price.
        </Text>

        {/* Expected Delivery Date */}
        <AppInput
          label="Expected Delivery Date"
          placeholder="e.g. 2026-11-25 or 3 Days"
          value={expectedDate}
          onChangeText={setExpectedDate}
        />

        {/* Live Order Calculation Summary */}
        <View style={styles.calculationBox}>
          <Text style={styles.calcTitle}>Order Calculation</Text>
          <View style={styles.calcRow}>
            <Text style={styles.calcLabel}>Quantity × Price:</Text>
            <Text style={styles.calcVal}>{parsedQty} × ₹{parsedPrice.toFixed(2)}</Text>
          </View>
          <View style={[styles.calcRow, styles.calcTotalRow]}>
            <Text style={styles.calcTotalLabel}>Total Order Amount:</Text>
            <Text style={styles.calcTotalVal}>{formatCurrency(calculatedTotal)}</Text>
          </View>
        </View>
      </AppModal>

      {/* Receive Order Modal */}
      <AppModal
        visible={receiveModal}
        onClose={() => setReceiveModal(false)}
        title="Receive Purchase Order"
        footer={
          <AppButton
            title="Confirm Receipt & Update Stock"
            onPress={handleConfirmReceive}
            loading={receivingOrder}
            icon={<AppIcon name="check" size={18} color="#FFFFFF" />}
          />
        }
      >
        {activeOrder ? (
          <>
            <View style={styles.receiveSummaryCard}>
              <Text style={styles.recOrderNo}>{activeOrder.order_number}</Text>
              <Text style={styles.recItemText}>Product: {activeOrder.product_name}</Text>
              <Text style={styles.recItemText}>Supplier: {activeOrder.supplier_name}</Text>
              <Text style={styles.recItemText}>Ordered Qty: {activeOrder.quantity} Units</Text>
              <Text style={styles.recItemText}>Total Amount: {formatCurrency(activeOrder.total_amount)}</Text>
            </View>

            <AppInput
              label="Received Quantity"
              placeholder="e.g. 20"
              keyboardType="numeric"
              value={receivedQty}
              onChangeText={setReceivedQty}
              required
            />

            <AppInput
              label="Batch / Lot Number"
              placeholder="e.g. LOT-2026-NOV"
              value={batchNumber}
              onChangeText={setBatchNumber}
            />

            <CalendarDatePicker
              label="Expiry Date (if applicable)"
              placeholder="Select expiry date"
              value={expiryDate}
              onChange={setExpiryDate}
              allowClear
            />

            <Text style={styles.receiveNotice}>
              Upon confirmation, inventory stock will increase, a batch record will be logged, and supplier balance will be updated in the ledger.
            </Text>
          </>
        ) : null}
      </AppModal>

      {/* Pay Order Modal */}
      <AppModal
        visible={payModal}
        onClose={() => setPayModal(false)}
        title="Pay Supplier Order"
        footer={
          <AppButton
            title="Record Payment"
            onPress={handleConfirmPay}
            loading={payingOrder}
            icon={<AppIcon name="rupee" size={18} color="#FFFFFF" />}
          />
        }
      >
        {activeOrder ? (
          <>
            <View style={styles.receiveSummaryCard}>
              <Text style={styles.recOrderNo}>{activeOrder.order_number}</Text>
              <Text style={styles.recItemText}>Supplier: {activeOrder.supplier_name}</Text>
              <Text style={styles.recItemText}>Order Total: {formatCurrency(activeOrder.total_amount)}</Text>
              <Text style={styles.recItemText}>Already Paid: {formatCurrency(activeOrder.paid_amount || 0)}</Text>
              <Text style={[styles.recItemText, { fontWeight: '700', color: Colors.error }]}>
                Remaining Balance: {formatCurrency(Math.max(0, (activeOrder.total_amount || 0) - (activeOrder.paid_amount || 0)))}
              </Text>
            </View>

            <AppInput
              label="Payment Amount"
              keyboardType="numeric"
              value={payAmount}
              onChangeText={setPayAmount}
              leftIcon={<Text style={styles.rupeePrefix}>₹</Text>}
              required
            />

            <AppDropdown
              label="Payment Method"
              items={PAYMENT_METHODS}
              selectedValue={payMethod}
              onSelect={(val) => setPayMethod(String(val))}
            />
          </>
        ) : null}
      </AppModal>
    </View>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  container: {
    flex: 1,
  },
  skeletonContainer: {
    padding: 16,
  },
  listContent: {
    padding: 16,
  },
  addHeaderBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.primaryOrange,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
  },
  addHeaderBtnText: {
    color: '#FFFFFF',
    fontWeight: '700',
    fontSize: 13,
    marginLeft: 4,
  },
  orderCard: {
    marginBottom: 12,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
    paddingBottom: 10,
  },
  orderId: {
    fontSize: 16,
    fontWeight: '700',
    color: Colors.darkText,
  },
  orderDate: {
    fontSize: 12,
    color: Colors.secondaryText,
    marginTop: 2,
  },
  badgeRow: {
    flexDirection: 'row',
  },
  statusBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
    marginLeft: 6,
  },
  badgeSuccess: {
    backgroundColor: '#DCFCE7',
  },
  badgeWarning: {
    backgroundColor: '#FEF3C7',
  },
  badgeInfo: {
    backgroundColor: '#FFF3E0',
  },
  badgeText: {
    fontSize: 11,
    fontWeight: '700',
  },
  badgeTextSuccess: {
    color: '#15803D',
  },
  badgeTextWarning: {
    color: '#B45309',
  },
  badgeTextInfo: {
    color: '#E65100',
  },
  cardBody: {
    paddingVertical: 10,
  },
  infoRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  infoLabel: {
    fontSize: 13,
    color: Colors.secondaryText,
  },
  infoValue: {
    fontSize: 13,
    fontWeight: '600',
    color: Colors.darkText,
  },
  totalValue: {
    fontSize: 15,
    fontWeight: '700',
    color: Colors.darkText,
  },
  pendingValue: {
    fontSize: 14,
    fontWeight: '700',
    color: Colors.error,
  },
  cardFooter: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    borderTopWidth: 1,
    borderTopColor: '#F3F4F6',
    paddingTop: 10,
  },
  receiveBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.primaryOrange,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 10,
    marginRight: 8,
  },
  receiveBtnText: {
    color: '#FFFFFF',
    fontWeight: '700',
    fontSize: 12,
    marginLeft: 4,
  },
  payBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1.2,
    borderColor: Colors.primaryOrange,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 8,
  },
  payBtnText: {
    color: Colors.primaryOrange,
    fontWeight: '700',
    fontSize: 12,
    marginLeft: 4,
  },
  settledBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 6,
    backgroundColor: '#F3F4F6',
  },
  settledText: {
    color: Colors.secondaryText,
    fontSize: 12,
    fontWeight: '600',
  },
  readOnlyRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    padding: 12,
    backgroundColor: '#F9FAFB',
    borderRadius: 8,
    marginBottom: 12,
  },
  readOnlyLabel: {
    fontSize: 13,
    color: Colors.secondaryText,
    fontWeight: '600',
  },
  readOnlyVal: {
    fontSize: 14,
    fontWeight: '700',
    color: Colors.primaryOrange,
  },
  twoCol: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  col: {
    width: '48%',
  },
  rupeePrefix: {
    fontSize: 15,
    fontWeight: '700',
    color: Colors.primaryOrange,
  },
  noteText: {
    fontSize: 11,
    color: Colors.secondaryText,
    fontStyle: 'italic',
    marginTop: -8,
    marginBottom: 12,
  },
  calculationBox: {
    backgroundColor: '#FFF3E0',
    borderWidth: 1,
    borderColor: '#FFE0B2',
    borderRadius: 10,
    padding: 12,
    marginTop: 8,
  },
  calcTitle: {
    fontSize: 13,
    fontWeight: '700',
    color: Colors.darkOrange,
    marginBottom: 6,
  },
  calcRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  calcLabel: {
    fontSize: 12,
    color: Colors.secondaryText,
  },
  calcVal: {
    fontSize: 12,
    fontWeight: '600',
    color: Colors.darkText,
  },
  calcTotalRow: {
    borderTopWidth: 1,
    borderTopColor: '#FFE0B2',
    paddingTop: 6,
    marginTop: 4,
  },
  calcTotalLabel: {
    fontSize: 13,
    fontWeight: '700',
    color: Colors.darkText,
  },
  calcTotalVal: {
    fontSize: 15,
    fontWeight: '800',
    color: Colors.primaryOrange,
  },
  receiveSummaryCard: {
    backgroundColor: '#F9FAFB',
    padding: 12,
    borderRadius: 8,
    marginBottom: 14,
  },
  recOrderNo: {
    fontSize: 15,
    fontWeight: '700',
    color: Colors.darkText,
    marginBottom: 4,
  },
  recItemText: {
    fontSize: 13,
    color: Colors.secondaryText,
    marginBottom: 2,
  },
  receiveNotice: {
    fontSize: 12,
    color: Colors.secondaryText,
    lineHeight: 16,
    marginTop: 8,
  },
});

export default PurchaseOrderScreen;
