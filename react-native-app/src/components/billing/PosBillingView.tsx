import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TextInput,
  TouchableOpacity,
  Alert,
  Modal,
  RefreshControl,
} from 'react-native';
import { useNavigation, useRoute } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { RootStackParamList } from '../../navigation/types';
import { useFocusEffect } from '../../grocery/grocery_components/hooks/useFocusEffect';
import { useTheme } from '../../grocery/grocery_components/hooks/useTheme';
import { useSettings } from '../../navigation/context/SettingsContext';
import { useStore } from '../../navigation/context/StoreContext';
import { useToast } from '../common/ToastProvider';
import { Product } from '../../api/types';
import AppHeader from '../../grocery/grocery_components/components/layout/AppHeader';
import AppCard from '../../grocery/grocery_components/components/common/AppCard';
import AppButton from '../../grocery/grocery_components/components/common/AppButton';
import AppInput from '../../grocery/grocery_components/components/common/AppInput';
import AppIcon from '../../grocery/grocery_components/components/icons/AppIcon';
import TableSkeleton from '../../grocery/grocery_components/components/skeletons/TableSkeleton';
import { formatCurrency } from '../../grocery/grocery_components/utils/formatters';

type PosNavProp = NativeStackNavigationProp<RootStackParamList>;

export interface PosBillingServiceDeps {
  productService: {
    getProducts: (params?: any) => Promise<Product[]>;
  };
  customerApi: {
    listCustomers: (params?: any) => Promise<any>;
    createCustomer: (data: any) => Promise<any>;
  };
  billingApi: {
    makeBill: (data: any) => Promise<any>;
  };
  isGrocery?: boolean;
}

interface CartLineItem {
  id: string;
  productId: string;
  name: string;
  unit: string;
  quantity: number;
  sellingPrice: number;
  gstRate: number;
  availableStock: number;
}

type PaymentMethodCode = 'CASH' | 'UPI' | 'CARD' | 'KHATA';

const PAYMENT_METHODS: { label: string; value: PaymentMethodCode; icon: string }[] = [
  { label: 'Cash', value: 'CASH', icon: 'DollarSign' },
  { label: 'UPI', value: 'UPI', icon: 'Smartphone' },
  { label: 'Credit/Debit Card', value: 'CARD', icon: 'CreditCard' },
  { label: 'Debit (Khata)', value: 'KHATA', icon: 'BookOpen' },
];

const getProductStock = (p: any): number =>
  Number(p?.available_stock ?? p?.current_stock ?? p?.stock_quantity ?? p?.total_stock ?? 0);

const getProductPrice = (p: any): number =>
  Number(p?.selling_price_with_tax ?? p?.selling_price ?? p?.mrp ?? 0);

const getProductGst = (p: any): number =>
  Number(p?.selling_gst_rate ?? p?.tax_rate ?? p?.gst_rate ?? 0);

const getCustomerBalance = (c: any): number =>
  Number(c?.pending_bill_amount ?? c?.total_due ?? c?.balance ?? c?.outstanding_balance ?? 0);

export const PosBillingView: React.FC<PosBillingServiceDeps> = ({
  productService,
  customerApi,
  billingApi,
  isGrocery = false,
}) => {
  const navigation = useNavigation<PosNavProp>();
  const route = useRoute();
  const { colors, isDark } = useTheme();
  const { currency, playBillSound, invoiceTemplate } = useSettings();
  const { currentStore } = useStore();
  const { showToast } = useToast();

  // Catalog & Customer State
  const [products, setProducts] = useState<Product[]>([]);
  const [customers, setCustomers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // Search Filters
  const [productSearch, setProductSearch] = useState('');
  const [customerSearch, setCustomerSearch] = useState('');
  const [showCustomerModal, setShowCustomerModal] = useState(false);

  // Selected Customer (optional for Cash/UPI/Card, required for Khata)
  const [selectedCustomer, setSelectedCustomer] = useState<any | null>(null);

  // Cart & Payment State
  const [cartItems, setCartItems] = useState<CartLineItem[]>([]);
  const [overallDiscount, setOverallDiscount] = useState<string>('0');
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethodCode>('CASH');
  const [paidAmountInput, setPaidAmountInput] = useState<string>('');
  const [billNotes, setBillNotes] = useState<string>('');
  const [submitting, setSubmitting] = useState(false);
  const [idempotencyKey, setIdempotencyKey] = useState(
    () => `bill-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
  );

  // Quick Add Customer Modal
  const [showAddCustomerModal, setShowAddCustomerModal] = useState(false);
  const [newCustName, setNewCustName] = useState('');
  const [newCustPhone, setNewCustPhone] = useState('');
  const [creatingCust, setCreatingCust] = useState(false);

  const loadData = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    try {
      const [prods, custsRes] = await Promise.all([
        productService.getProducts({ isActive: true, stockFilter: 'in_stock', limit: 200 }).catch(() => []),
        customerApi.listCustomers({ limit: 100 }).catch(() => ({ customers: [] })),
      ]);
      const inStockOnly = (Array.isArray(prods) ? prods : []).filter(
        (p: any) => p?.is_active !== false && getProductStock(p) > 0
      );
      setProducts(inStockOnly);
      const custList = Array.isArray(custsRes)
        ? custsRes
        : Array.isArray(custsRes?.customers)
        ? custsRes.customers
        : Array.isArray(custsRes?.items)
        ? custsRes.items
        : [];
      setCustomers(custList);

      // Sync selected customer balance if still selected
      setSelectedCustomer((prev: any) => {
        if (!prev) return null;
        return custList.find((c: any) => c.id === prev.id) || prev;
      });
    } catch (err) {
      console.warn('POS Load Error:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [productService, customerApi]);

  useFocusEffect(
    useCallback(() => {
      loadData(false);
    }, [loadData])
  );

  // Auto-lock paid amount to ₹0 when Debit (Khata) is selected
  useEffect(() => {
    if (paymentMethod === 'KHATA') {
      setPaidAmountInput('0');
    }
  }, [paymentMethod]);

  const filteredProducts = useMemo(() => {
    const q = productSearch.trim().toLowerCase();
    return products.filter((p: any) => {
      if (getProductStock(p) <= 0) return false;
      if (!q) return true;
      const name = String(p.product_name || p.name || '').toLowerCase();
      const sku = String(p.product_code || p.sku || '').toLowerCase();
      const barcode = String(p.barcode || '').toLowerCase();
      return name.includes(q) || sku.includes(q) || barcode.includes(q);
    });
  }, [products, productSearch]);

  const filteredCustomers = useMemo(() => {
    const q = customerSearch.trim().toLowerCase();
    if (!q) return customers;
    return customers.filter((c) => {
      const name = String(c.name || '').toLowerCase();
      const phone = String(c.phone || '').toLowerCase();
      return name.includes(q) || phone.includes(q);
    });
  }, [customers, customerSearch]);

  const cartQtyByProductId = useMemo(() => {
    const map: Record<string, number> = {};
    cartItems.forEach((item) => {
      map[item.productId] = (map[item.productId] || 0) + item.quantity;
    });
    return map;
  }, [cartItems]);

  const handleAddProduct = (p: any) => {
    const pid = String(p.id);
    const avail = getProductStock(p);
    if (avail <= 0) {
      showToast('This product is currently out of stock.', 'error');
      return;
    }

    const pName = p.product_name || p.name || 'Product';
    const existing = cartItems.find((item) => item.productId === pid);
    if (existing) {
      if (existing.quantity + 1 > avail) {
        showToast(
          `Only ${avail} ${existing.unit} available for "${existing.name}".`,
          'error',
        );
        return;
      }
      setCartItems((prev) =>
        prev.map((item) =>
          item.productId === pid ? { ...item, quantity: item.quantity + 1, availableStock: avail } : item
        )
      );
      showToast(`${existing.name} (${existing.quantity + 1} ${existing.unit})`, 'success', 1400);
    } else {
      const newItem: CartLineItem = {
        id: `${pid}_${Date.now()}`,
        productId: pid,
        name: pName,
        unit: p.selling_unit || p.unit || 'PCS',
        quantity: 1,
        sellingPrice: getProductPrice(p),
        gstRate: getProductGst(p),
        availableStock: avail,
      };
      setCartItems((prev) => [...prev, newItem]);
      showToast(`Added "${pName}" to bill`, 'success', 1500);
    }
  };

  const updateItemQty = (rowId: string, delta: number) => {
    setCartItems((prev) => {
      const next: CartLineItem[] = [];
      for (const item of prev) {
        if (item.id !== rowId) {
          next.push(item);
          continue;
        }
        const target = item.quantity + delta;
        if (target <= 0) continue;
        if (target > item.availableStock) {
          showToast(
            `Cannot add more than ${item.availableStock} ${item.unit} for "${item.name}".`,
            'error',
          );
          next.push(item);
        } else {
          next.push({ ...item, quantity: target });
        }
      }
      return next;
    });
  };

  const removeItem = (rowId: string) => {
    const target = cartItems.find((i) => i.id === rowId);
    setCartItems((prev) => prev.filter((item) => item.id !== rowId));
    if (target) {
      showToast(`Removed "${target.name}" from bill`, 'info', 1400);
    }
  };

  const clearEntireCart = () => {
    setCartItems([]);
    setOverallDiscount('0');
    setPaidAmountInput(paymentMethod === 'KHATA' ? '0' : '');
    setBillNotes('');
  };

  // Calculations:
  // Product selling price is GST-inclusive when gstRate > 0:
  // Taxable = LineTotal / (1 + GST/100), Tax = LineTotal - Taxable
  const totals = useMemo(() => {
    let itemsTotal = 0;
    let totalTaxable = 0;
    let totalTax = 0;

    cartItems.forEach((item) => {
      const lineTotal = item.quantity * item.sellingPrice;
      const rate = item.gstRate || 0;
      const taxable = rate > 0 ? lineTotal / (1 + rate / 100) : lineTotal;
      const tax = lineTotal - taxable;
      itemsTotal += lineTotal;
      totalTaxable += taxable;
      totalTax += tax;
    });

    const discount = Math.min(parseFloat(overallDiscount) || 0, itemsTotal);
    const grandTotal = Math.max(0, Math.round((itemsTotal - discount) * 100) / 100);

    let paidAmount = grandTotal;
    if (paymentMethod === 'KHATA') {
      paidAmount = 0;
    } else if (paidAmountInput.trim() !== '') {
      paidAmount = Math.min(grandTotal, Math.max(0, parseFloat(paidAmountInput) || 0));
    }

    const pendingAmount = Math.max(0, Math.round((grandTotal - paidAmount) * 100) / 100);
    const existingKhataBalance = selectedCustomer ? getCustomerBalance(selectedCustomer) : 0;
    const newKhataBalance =
      paymentMethod === 'KHATA' ? existingKhataBalance + grandTotal : existingKhataBalance + pendingAmount;

    return {
      subtotal: Math.round(totalTaxable * 100) / 100,
      itemsTotal: Math.round(itemsTotal * 100) / 100,
      totalTax: Math.round(totalTax * 100) / 100,
      discount: Math.round(discount * 100) / 100,
      grandTotal,
      paidAmount,
      pendingAmount,
      existingKhataBalance,
      newKhataBalance,
    };
  }, [cartItems, overallDiscount, paidAmountInput, paymentMethod, selectedCustomer]);

  const handleCreateCustomer = async () => {
    if (!newCustName.trim()) {
      showToast('Please enter customer name.', 'error');
      return;
    }
    setCreatingCust(true);
    try {
      const created = await customerApi.createCustomer({
        name: newCustName.trim(),
        phone: newCustPhone.trim() || undefined,
      });
      setCustomers((prev) => [created, ...prev]);
      setSelectedCustomer(created);
      setShowAddCustomerModal(false);
      setShowCustomerModal(false);
      setNewCustName('');
      setNewCustPhone('');
      showToast(`Customer "${created?.name || newCustName.trim()}" added`, 'success');
    } catch (err: any) {
      showToast(err?.response?.data?.detail || err?.message || 'Failed to add customer.', 'error');
    } finally {
      setCreatingCust(false);
    }
  };

  const handleMakeBill = async () => {
    if (cartItems.length === 0) {
      showToast('Please add at least one product to the bill.', 'error');
      return;
    }

    // Double-check stock limits before submitting
    for (const item of cartItems) {
      if (item.quantity > item.availableStock) {
        showToast(
          `Only ${item.availableStock} ${item.unit} available for "${item.name}".`,
          'error',
        );
        return;
      }
    }

    if (paymentMethod === 'KHATA' && !selectedCustomer) {
      showToast('Debit (Khata) billing requires selecting a customer.', 'error');
      setShowCustomerModal(true);
      return;
    }

    setSubmitting(true);
    try {
      const isKhata = paymentMethod === 'KHATA';
      const paidVal = isKhata ? 0 : totals.paidAmount;

      const payload: any = isGrocery
        ? {
            customer_type: isKhata ? 'khata' : 'walk_in',
            customer_id: selectedCustomer ? selectedCustomer.id : null,
            walk_in_name: selectedCustomer ? selectedCustomer.name : 'Walk-in Customer',
            walk_in_phone: selectedCustomer?.phone || undefined,
            customer_name: selectedCustomer ? selectedCustomer.name : 'Walk-in Customer',
            customer_phone: selectedCustomer?.phone || undefined,
            discount_amount: totals.discount,
            paid_amount: paidVal,
            payment_method: paymentMethod,
            template_id: invoiceTemplate || 'modern_orange',
            idempotency_key: idempotencyKey,
            notes: billNotes.trim() || undefined,
            items: cartItems.map((item) => ({
              product_id: item.productId,
              product_name: item.name,
              price_with_tax: item.sellingPrice,
              selling_price: item.sellingPrice,
              gst_rate: item.gstRate,
              unit: item.unit,
              qty: item.quantity,
              quantity: item.quantity,
            })),
          }
        : {
            customer_type: isKhata ? 'KHATA' : 'WALK_IN',
            customer_id: selectedCustomer ? selectedCustomer.id : undefined,
            customer_name: selectedCustomer ? selectedCustomer.name : 'Walk-in Customer',
            customer_phone: selectedCustomer?.phone || undefined,
            discount_amount: totals.discount,
            paid_amount: paidVal,
            payment_method: paymentMethod,
            template_id: invoiceTemplate || 'modern_orange',
            idempotency_key: idempotencyKey,
            notes: billNotes.trim() || undefined,
            items: cartItems.map((item) => ({
              product_id: item.productId,
              product_name: item.name,
              quantity: item.quantity,
              unit: item.unit,
              selling_price: item.sellingPrice,
              gst_rate: item.gstRate,
            })),
          };

      const result = await billingApi.makeBill(payload);
      playBillSound();

      // Clear cart, rotate idempotency key, and refresh product stock + customers immediately
      setCartItems([]);
      setOverallDiscount('0');
      setPaidAmountInput(paymentMethod === 'KHATA' ? '0' : '');
      setBillNotes('');
      setIdempotencyKey(`bill-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`);
      await loadData(false);
      showToast(
        `Bill ${result?.invoice_number || ''} generated successfully!`.trim(),
        'success',
      );

      navigation.navigate('Invoice', {
        invoiceId: result.invoice_id || result.id || 1,
        invoiceData: result,
      });
    } catch (err: any) {
      showToast(
        err?.response?.data?.detail || err?.message || 'Failed to generate bill.',
        'error',
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <View style={{ flex: 1, backgroundColor: colors.background }}>
      <AppHeader
        title="Make Bill"
        subtitle={currentStore?.name || 'Tulsi Mart POS'}
        showBack={route.name === 'PosBilling'}
        rightAction={
          cartItems.length > 0 ? (
            <TouchableOpacity onPress={clearEntireCart} style={styles.clearCartBtn}>
              <AppIcon name="Trash2" size={15} color="#EF4444" />
              <Text style={styles.clearCartText}>Clear</Text>
            </TouchableOpacity>
          ) : undefined
        }
      />

      {loading && products.length === 0 ? (
        <View style={{ padding: 16 }}>
          <TableSkeleton rows={6} />
        </View>
      ) : (
        <ScrollView
          showsVerticalScrollIndicator={true}
          persistentScrollbar={true}
          nestedScrollEnabled={true}
          contentContainerStyle={styles.scrollContainer}
          keyboardShouldPersistTaps="handled"
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={() => loadData(true)}
              colors={['#F57C00']}
              tintColor="#F57C00"
            />
          }
        >
          {/* 1. Product Selection (2-Column In-Stock Grid) */}
          <AppCard style={styles.sectionCard}>
            <View style={styles.sectionHeaderRow}>
              <View style={styles.stepTitleRow}>
                <View style={styles.stepPill}>
                  <Text style={styles.stepPillText}>1</Text>
                </View>
                <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
                  Select Products
                </Text>
              </View>
              <View style={styles.countBadge}>
                <Text style={styles.countBadgeText}>{filteredProducts.length} in stock</Text>
              </View>
            </View>

            {/* Product Search Input */}
            <View
              style={[
                styles.searchBar,
                {
                  backgroundColor: colors.inputBg,
                  borderColor: colors.inputBorder,
                },
              ]}
            >
              <AppIcon name="Search" size={17} color={colors.textMuted} />
              <TextInput
                style={[styles.searchInput, { color: colors.textPrimary }]}
                placeholder="Search available products..."
                placeholderTextColor={colors.textPlaceholder}
                value={productSearch}
                onChangeText={setProductSearch}
              />
              {productSearch.length > 0 && (
                <TouchableOpacity onPress={() => setProductSearch('')} style={{ padding: 4 }}>
                  <AppIcon name="X" size={16} color={colors.textMuted} />
                </TouchableOpacity>
              )}
            </View>

            {/* Exactly 2 products per row */}
            {filteredProducts.length === 0 ? (
              <View style={styles.emptyProductBox}>
                <AppIcon name="Package" size={34} color="#F57C00" />
                <Text style={[styles.emptyTitle, { color: colors.textPrimary }]}>
                  No In-Stock Products Available
                </Text>
                <Text style={[styles.emptySub, { color: colors.textSecondary }]}>
                  {productSearch.trim()
                    ? 'No in-stock products match your search. Try another keyword.'
                    : 'All products are out of stock or none added yet. Restock or add products to start billing.'}
                </Text>
              </View>
            ) : (
              <View style={styles.productGrid}>
                {filteredProducts.map((p: any) => {
                  const pid = String(p.id);
                  const stock = getProductStock(p);
                  const price = getProductPrice(p);
                  const unit = p.selling_unit || p.unit || 'PCS';
                  const inCart = cartQtyByProductId[pid] || 0;
                  const cartRow = cartItems.find((item) => item.productId === pid);
                  const atLimit = inCart >= stock;

                  return (
                    <View
                      key={pid}
                      style={[
                        styles.productCard,
                        {
                          backgroundColor: isDark ? colors.surfaceSubtle : '#FFFFFF',
                          borderColor: inCart > 0 ? '#F57C00' : colors.border,
                        },
                      ]}
                    >
                      <View>
                        <Text
                          style={[styles.prodName, { color: colors.textPrimary }]}
                          numberOfLines={2}
                        >
                          {p.product_name || p.name}
                        </Text>
                        <Text style={styles.prodPrice}>
                          {formatCurrency(price, currency)}
                        </Text>
                        <Text style={[styles.prodStock, { color: colors.textSecondary }]}>
                          Stock: {stock % 1 === 0 ? stock : stock.toFixed(2)} {unit}
                        </Text>
                      </View>

                      {cartRow ? (
                        <View style={styles.cardStepper}>
                          <TouchableOpacity
                            onPress={() => updateItemQty(cartRow.id, -1)}
                            style={styles.cardStepBtn}
                          >
                            <Text style={styles.cardStepText}>−</Text>
                          </TouchableOpacity>
                          <Text style={styles.cardStepQty}>{cartRow.quantity}</Text>
                          <TouchableOpacity
                            onPress={() => updateItemQty(cartRow.id, 1)}
                            disabled={atLimit}
                            style={[
                              styles.cardStepBtn,
                              { backgroundColor: atLimit ? '#E2E8F0' : '#F57C00' },
                            ]}
                          >
                            <Text style={[styles.cardStepText, { color: '#FFFFFF' }]}>+</Text>
                          </TouchableOpacity>
                        </View>
                      ) : (
                        <TouchableOpacity
                          onPress={() => handleAddProduct(p)}
                          activeOpacity={0.8}
                          style={styles.addBtn}
                        >
                          <AppIcon name="Plus" size={14} color="#FFFFFF" />
                          <Text style={styles.addBtnText}>Add</Text>
                        </TouchableOpacity>
                      )}
                    </View>
                  );
                })}
              </View>
            )}
          </AppCard>

          {/* 2. Customer Selection (Optional for Cash/UPI/Card, Required for Khata) */}
          <AppCard style={styles.sectionCard}>
            <View style={styles.sectionHeaderRow}>
              <View style={styles.stepTitleRow}>
                <View style={styles.stepPill}>
                  <Text style={styles.stepPillText}>2</Text>
                </View>
                <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
                  Customer (Optional)
                </Text>
              </View>
              <TouchableOpacity
                onPress={() => setShowAddCustomerModal(true)}
                style={styles.quickAddCustBtn}
              >
                <AppIcon name="Plus" size={14} color="#F57C00" />
                <Text style={styles.quickAddCustText}>New Customer</Text>
              </TouchableOpacity>
            </View>

            <TouchableOpacity
              onPress={() => setShowCustomerModal(true)}
              activeOpacity={0.75}
              style={[
                styles.customerSelectorBtn,
                {
                  backgroundColor: colors.inputBg,
                  borderColor: selectedCustomer ? '#F57C00' : colors.inputBorder,
                },
              ]}
            >
              <View style={{ flex: 1 }}>
                <Text style={[styles.customerSelectorName, { color: colors.textPrimary }]}>
                  {selectedCustomer ? selectedCustomer.name : 'Walk-in Customer (No Customer Selected)'}
                </Text>
                <Text style={[styles.customerSelectorSub, { color: colors.textSecondary }]}>
                  {selectedCustomer
                    ? `${selectedCustomer.phone || 'No phone'} • Khata Bal: ${formatCurrency(
                        getCustomerBalance(selectedCustomer),
                        currency
                      )}`
                    : 'Tap to search & select a customer or leave as Walk-in'}
                </Text>
              </View>
              {selectedCustomer ? (
                <TouchableOpacity
                  onPress={() => setSelectedCustomer(null)}
                  style={{ padding: 6 }}
                >
                  <AppIcon name="X" size={16} color="#EF4444" />
                </TouchableOpacity>
              ) : (
                <AppIcon name="Search" size={18} color="#F57C00" />
              )}
            </TouchableOpacity>
          </AppCard>

          {/* 3. Bill Cart Items */}
          <AppCard style={styles.sectionCard}>
            <View style={styles.sectionHeaderRow}>
              <View style={styles.stepTitleRow}>
                <View style={styles.stepPill}>
                  <Text style={styles.stepPillText}>3</Text>
                </View>
                <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
                  Bill Items ({cartItems.length})
                </Text>
              </View>
              {cartItems.length > 0 && (
                <Text style={{ fontSize: 14, fontWeight: '800', color: '#F57C00' }}>
                  {formatCurrency(totals.itemsTotal, currency)}
                </Text>
              )}
            </View>

            {cartItems.length === 0 ? (
              <View style={styles.emptyCartBox}>
                <AppIcon name="ShoppingBag" size={32} color="#CBD5E1" />
                <Text style={[styles.emptyCartText, { color: colors.textSecondary }]}>
                  No items added yet. Tap "Add" on any product above.
                </Text>
              </View>
            ) : (
              cartItems.map((item, idx) => {
                const lineTotal = item.quantity * item.sellingPrice;
                const atLimit = item.quantity >= item.availableStock;
                return (
                  <View
                    key={item.id}
                    style={[styles.cartItemRow, { borderBottomColor: colors.borderLight }]}
                  >
                    <View style={{ flex: 1, marginRight: 8 }}>
                      <Text style={[styles.cartItemName, { color: colors.textPrimary }]} numberOfLines={1}>
                        {idx + 1}. {item.name}
                      </Text>
                      <Text style={[styles.cartItemMeta, { color: colors.textSecondary }]}>
                        {formatCurrency(item.sellingPrice, currency)} / {item.unit} • Stock: {item.availableStock}
                        {item.gstRate > 0 ? ` • GST ${item.gstRate}%` : ''}
                      </Text>
                    </View>

                    <View style={styles.cartQtyStepper}>
                      <TouchableOpacity
                        onPress={() => updateItemQty(item.id, -1)}
                        style={styles.stepperBtn}
                      >
                        <Text style={styles.stepperBtnText}>−</Text>
                      </TouchableOpacity>
                      <Text style={[styles.stepperQtyText, { color: colors.textPrimary }]}>
                        {item.quantity}
                      </Text>
                      <TouchableOpacity
                        onPress={() => updateItemQty(item.id, 1)}
                        disabled={atLimit}
                        style={[
                          styles.stepperBtn,
                          { backgroundColor: atLimit ? '#E2E8F0' : '#FFF3E0' },
                        ]}
                      >
                        <Text style={[styles.stepperBtnText, { color: atLimit ? '#94A3B8' : '#F57C00' }]}>
                          +
                        </Text>
                      </TouchableOpacity>
                    </View>

                    <View style={{ alignItems: 'flex-end', minWidth: 74, marginLeft: 8 }}>
                      <Text style={[styles.cartLineTotal, { color: colors.textPrimary }]}>
                        {formatCurrency(lineTotal, currency)}
                      </Text>
                      <TouchableOpacity onPress={() => removeItem(item.id)} style={{ paddingTop: 2 }}>
                        <Text style={{ fontSize: 11.5, color: '#EF4444', fontWeight: '600' }}>
                          Remove
                        </Text>
                      </TouchableOpacity>
                    </View>
                  </View>
                );
              })
            )}
          </AppCard>

          {/* 4. Totals & 4 Payment Methods */}
          <AppCard style={styles.sectionCard}>
            <View style={styles.stepTitleRow}>
              <View style={styles.stepPill}>
                <Text style={styles.stepPillText}>4</Text>
              </View>
              <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
                Payment & Total
              </Text>
            </View>

            <View style={styles.summaryHighlightBox}>
              <View style={styles.calcRow}>
                <Text style={styles.calcLabel}>Subtotal (Taxable)</Text>
                <Text style={styles.calcValue}>{formatCurrency(totals.subtotal, currency)}</Text>
              </View>
              <View style={styles.calcRow}>
                <Text style={styles.calcLabel}>Applicable Tax (GST)</Text>
                <Text style={styles.calcValue}>{formatCurrency(totals.totalTax, currency)}</Text>
              </View>
              <View style={styles.calcRow}>
                <Text style={styles.calcLabel}>Discount (₹)</Text>
                <TextInput
                  style={styles.discountInput}
                  keyboardType="decimal-pad"
                  value={overallDiscount}
                  onChangeText={setOverallDiscount}
                  placeholder="0"
                />
              </View>
              <View style={[styles.calcRow, styles.grandTotalRow]}>
                <Text style={styles.grandTotalLabel}>Total Bill Amount</Text>
                <Text style={styles.grandTotalValue}>{formatCurrency(totals.grandTotal, currency)}</Text>
              </View>
            </View>

            <Text style={[styles.fieldLabel, { marginTop: 14, marginBottom: 8, color: colors.textPrimary }]}>
              Payment Method
            </Text>
            <View style={styles.paymentGrid}>
              {PAYMENT_METHODS.map((pm) => {
                const active = paymentMethod === pm.value;
                return (
                  <TouchableOpacity
                    key={pm.value}
                    activeOpacity={0.8}
                    onPress={() => setPaymentMethod(pm.value)}
                    style={[
                      styles.paymentOptionBtn,
                      {
                        backgroundColor: active ? '#F57C00' : colors.surfaceSubtle,
                        borderColor: active ? '#F57C00' : colors.border,
                      },
                    ]}
                  >
                    <AppIcon
                      name={pm.icon as any}
                      size={16}
                      color={active ? '#FFFFFF' : '#F57C00'}
                    />
                    <Text
                      style={[
                        styles.paymentOptionText,
                        { color: active ? '#FFFFFF' : colors.textPrimary },
                      ]}
                    >
                      {pm.label}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>

            {/* Khata Summary vs Standard Payment Input */}
            {paymentMethod === 'KHATA' ? (
              <View style={styles.khataSummaryCard}>
                <View style={styles.khataRow}>
                  <Text style={styles.khataLabel}>Customer</Text>
                  <Text style={styles.khataValue}>
                    {selectedCustomer ? selectedCustomer.name : 'Select a customer above'}
                  </Text>
                </View>
                <View style={styles.khataRow}>
                  <Text style={styles.khataLabel}>Previous Khata Balance</Text>
                  <Text style={styles.khataValue}>
                    {formatCurrency(totals.existingKhataBalance, currency)}
                  </Text>
                </View>
                <View style={styles.khataRow}>
                  <Text style={styles.khataLabel}>Total Bill Amount</Text>
                  <Text style={styles.khataValue}>{formatCurrency(totals.grandTotal, currency)}</Text>
                </View>
                <View style={styles.khataRow}>
                  <Text style={styles.khataLabel}>Paid Amount (Auto ₹0)</Text>
                  <Text style={[styles.khataValue, { color: '#DC2626' }]}>
                    {formatCurrency(0, currency)}
                  </Text>
                </View>
                <View style={[styles.khataRow, styles.khataDivider]}>
                  <Text style={styles.khataBoldLabel}>Remaining / New Khata Balance</Text>
                  <Text style={styles.khataBoldValue}>
                    {formatCurrency(totals.newKhataBalance, currency)}
                  </Text>
                </View>
              </View>
            ) : (
              <View style={styles.paidRow}>
                <View style={{ flex: 1, marginRight: 8 }}>
                  <View style={styles.paidLabelRow}>
                    <Text style={[styles.fieldLabel, { color: colors.textSecondary }]}>Paid Amount (₹)</Text>
                    <TouchableOpacity onPress={() => setPaidAmountInput(String(totals.grandTotal))}>
                      <Text style={{ fontSize: 11.5, fontWeight: '700', color: '#F57C00' }}>
                        Full ₹{totals.grandTotal}
                      </Text>
                    </TouchableOpacity>
                  </View>
                  <AppInput
                    placeholder={String(totals.grandTotal)}
                    value={paidAmountInput}
                    onChangeText={setPaidAmountInput}
                    keyboardType="decimal-pad"
                  />
                </View>
                <View style={{ flex: 1 }}>
                  <Text style={[styles.fieldLabel, { color: colors.textSecondary }]}>Remaining Balance</Text>
                  <View style={styles.pendingDisplayBox}>
                    <Text
                      style={[
                        styles.pendingDisplayText,
                        totals.pendingAmount > 0 && { color: '#DC2626' },
                      ]}
                    >
                      {formatCurrency(totals.pendingAmount, currency)}
                    </Text>
                  </View>
                </View>
              </View>
            )}

            <AppInput
              label="Notes (Optional)"
              placeholder="Optional bill note..."
              value={billNotes}
              onChangeText={setBillNotes}
            />

            <AppButton
              title={
                paymentMethod === 'KHATA'
                  ? `Create Khata Bill • ${formatCurrency(totals.grandTotal, currency)}`
                  : `Generate Bill • ${formatCurrency(totals.grandTotal, currency)}`
              }
              onPress={handleMakeBill}
              loading={submitting}
              disabled={cartItems.length === 0 || submitting}
              style={styles.makeBillBtn}
            />
          </AppCard>
        </ScrollView>
      )}

      {/* Searchable Customer Selection Modal */}
      <Modal visible={showCustomerModal} transparent animationType="slide">
        <View style={styles.modalOverlay}>
          <View style={[styles.modalContent, { backgroundColor: colors.cardBg }]}>
            <View style={styles.modalHeader}>
              <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>Select Customer</Text>
              <TouchableOpacity onPress={() => setShowCustomerModal(false)}>
                <AppIcon name="X" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>

            <View
              style={[
                styles.searchBar,
                { backgroundColor: colors.inputBg, borderColor: colors.inputBorder, marginBottom: 10 },
              ]}
            >
              <AppIcon name="Search" size={16} color={colors.textMuted} />
              <TextInput
                style={[styles.searchInput, { color: colors.textPrimary }]}
                placeholder="Search customer by name or phone..."
                placeholderTextColor={colors.textPlaceholder}
                value={customerSearch}
                onChangeText={setCustomerSearch}
              />
            </View>

            <ScrollView style={{ maxHeight: 280 }} showsVerticalScrollIndicator={true}>
              {paymentMethod !== 'KHATA' && (
                <TouchableOpacity
                  onPress={() => {
                    setSelectedCustomer(null);
                    setShowCustomerModal(false);
                  }}
                  style={[styles.customerOptionRow, { borderBottomColor: colors.borderLight }]}
                >
                  <Text style={[styles.customerOptionName, { color: '#F57C00' }]}>
                    Walk-in Customer (No Customer)
                  </Text>
                  <Text style={{ fontSize: 12, color: colors.textSecondary }}>
                    Instant cash/UPI/card sale
                  </Text>
                </TouchableOpacity>
              )}

              {filteredCustomers.length === 0 ? (
                <Text style={{ textAlign: 'center', color: colors.textSecondary, paddingVertical: 20 }}>
                  No customers found. Tap "Add New Customer" below.
                </Text>
              ) : (
                filteredCustomers.map((c) => {
                  const bal = getCustomerBalance(c);
                  const isSel = selectedCustomer?.id === c.id;
                  return (
                    <TouchableOpacity
                      key={String(c.id)}
                      onPress={() => {
                        setSelectedCustomer(c);
                        setShowCustomerModal(false);
                      }}
                      style={[
                        styles.customerOptionRow,
                        { borderBottomColor: colors.borderLight },
                        isSel && { backgroundColor: '#FFF3E0' },
                      ]}
                    >
                      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Text style={[styles.customerOptionName, { color: colors.textPrimary }]}>
                          {c.name}
                        </Text>
                        <Text style={{ fontSize: 12.5, fontWeight: '700', color: bal > 0 ? '#DC2626' : '#2EAD64' }}>
                          Bal: {formatCurrency(bal, currency)}
                        </Text>
                      </View>
                      {c.phone ? (
                        <Text style={{ fontSize: 12, color: colors.textSecondary }}>{c.phone}</Text>
                      ) : null}
                    </TouchableOpacity>
                  );
                })
              )}
            </ScrollView>

            <AppButton
              title="+ Add New Customer"
              variant="outline"
              onPress={() => {
                setShowCustomerModal(false);
                setShowAddCustomerModal(true);
              }}
              style={{ marginTop: 12 }}
            />
          </View>
        </View>
      </Modal>

      {/* Quick Add Customer Modal */}
      <Modal visible={showAddCustomerModal} transparent animationType="slide">
        <View style={styles.modalOverlay}>
          <View style={[styles.modalContent, { backgroundColor: colors.cardBg }]}>
            <Text style={[styles.modalTitle, { color: colors.textPrimary, marginBottom: 12 }]}>
              Add New Customer
            </Text>
            <AppInput
              label="Customer Name *"
              placeholder="e.g. Ramesh Patel"
              value={newCustName}
              onChangeText={setNewCustName}
            />
            <AppInput
              label="Phone Number"
              placeholder="e.g. 9876543210"
              value={newCustPhone}
              onChangeText={setNewCustPhone}
              keyboardType="phone-pad"
            />
            <View style={styles.modalActions}>
              <AppButton
                title="Cancel"
                variant="outline"
                onPress={() => setShowAddCustomerModal(false)}
                style={{ flex: 1, marginRight: 8 }}
              />
              <AppButton
                title="Save & Select"
                onPress={handleCreateCustomer}
                loading={creatingCust}
                style={{ flex: 1 }}
              />
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  scrollContainer: {
    padding: 14,
    paddingBottom: 44,
  },
  sectionCard: {
    marginBottom: 12,
    padding: 14,
    borderRadius: 16,
  },
  sectionHeaderRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  stepTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  stepPill: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: '#F57C00',
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepPillText: {
    color: '#FFFFFF',
    fontSize: 12,
    fontWeight: '800',
  },
  sectionTitle: {
    fontSize: 15.5,
    fontWeight: '700',
  },
  countBadge: {
    backgroundColor: '#FFF3E0',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
  },
  countBadgeText: {
    fontSize: 11.5,
    fontWeight: '700',
    color: '#E65100',
  },
  searchBar: {
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1.2,
    borderRadius: 12,
    paddingHorizontal: 12,
    height: 44,
    marginBottom: 12,
    gap: 8,
  },
  searchInput: {
    flex: 1,
    fontSize: 14,
    paddingVertical: 0,
  },
  productGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: 10,
  },
  productCard: {
    width: '48.2%',
    borderWidth: 1.2,
    borderRadius: 14,
    padding: 11,
    justifyContent: 'space-between',
    minHeight: 126,
  },
  prodName: {
    fontSize: 13.5,
    fontWeight: '700',
    lineHeight: 18,
    marginBottom: 4,
  },
  prodPrice: {
    fontSize: 15,
    fontWeight: '800',
    color: '#F57C00',
    marginBottom: 2,
  },
  prodStock: {
    fontSize: 11.5,
    fontWeight: '600',
    marginBottom: 10,
  },
  addBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#F57C00',
    borderRadius: 10,
    paddingVertical: 8,
    gap: 4,
  },
  addBtnText: {
    color: '#FFFFFF',
    fontSize: 13,
    fontWeight: '700',
  },
  cardStepper: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: '#FFF3E0',
    borderRadius: 10,
    padding: 3,
  },
  cardStepBtn: {
    width: 30,
    height: 28,
    borderRadius: 8,
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
  },
  cardStepText: {
    fontSize: 16,
    fontWeight: '800',
    color: '#F57C00',
  },
  cardStepQty: {
    fontSize: 13.5,
    fontWeight: '800',
    color: '#212121',
  },
  emptyProductBox: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 28,
    paddingHorizontal: 16,
    backgroundColor: '#FFFBF5',
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#FFE0B2',
  },
  emptyTitle: {
    fontSize: 14.5,
    fontWeight: '700',
    marginTop: 8,
    textAlign: 'center',
  },
  emptySub: {
    fontSize: 12.5,
    marginTop: 4,
    textAlign: 'center',
    lineHeight: 18,
  },
  customerSelectorBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1.2,
    borderRadius: 12,
    paddingHorizontal: 12,
    paddingVertical: 11,
  },
  customerSelectorName: {
    fontSize: 14,
    fontWeight: '700',
  },
  customerSelectorSub: {
    fontSize: 12,
    marginTop: 2,
  },
  quickAddCustBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  quickAddCustText: {
    fontSize: 13,
    fontWeight: '700',
    color: '#F57C00',
  },
  emptyCartBox: {
    alignItems: 'center',
    paddingVertical: 22,
  },
  emptyCartText: {
    fontSize: 13,
    marginTop: 8,
    textAlign: 'center',
  },
  cartItemRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    borderBottomWidth: 1,
  },
  cartItemName: {
    fontSize: 13.5,
    fontWeight: '700',
  },
  cartItemMeta: {
    fontSize: 11.5,
    marginTop: 2,
  },
  cartQtyStepper: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  stepperBtn: {
    width: 28,
    height: 28,
    borderRadius: 8,
    backgroundColor: '#F1F5F9',
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepperBtnText: {
    fontSize: 16,
    fontWeight: '800',
    color: '#334155',
  },
  stepperQtyText: {
    fontSize: 13.5,
    fontWeight: '800',
    minWidth: 20,
    textAlign: 'center',
  },
  cartLineTotal: {
    fontSize: 13.5,
    fontWeight: '800',
  },
  summaryHighlightBox: {
    backgroundColor: '#FFFBF5',
    borderWidth: 1,
    borderColor: '#FFE0B2',
    borderRadius: 12,
    padding: 12,
    marginTop: 4,
  },
  calcRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 4,
  },
  calcLabel: {
    fontSize: 13,
    color: '#475569',
    fontWeight: '600',
  },
  calcValue: {
    fontSize: 13.5,
    color: '#1E293B',
    fontWeight: '700',
  },
  discountInput: {
    minWidth: 74,
    textAlign: 'right',
    borderWidth: 1,
    borderColor: '#CBD5E1',
    borderRadius: 8,
    paddingHorizontal: 8,
    paddingVertical: 4,
    fontSize: 13.5,
    fontWeight: '700',
    backgroundColor: '#FFFFFF',
    color: '#1E293B',
  },
  grandTotalRow: {
    borderTopWidth: 1,
    borderTopColor: '#FFE0B2',
    marginTop: 6,
    paddingTop: 8,
  },
  grandTotalLabel: {
    fontSize: 15,
    fontWeight: '800',
    color: '#212121',
  },
  grandTotalValue: {
    fontSize: 19,
    fontWeight: '900',
    color: '#F57C00',
  },
  fieldLabel: {
    fontSize: 13,
    fontWeight: '700',
  },
  paymentGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: 8,
    marginBottom: 14,
  },
  paymentOptionBtn: {
    width: '48.5%',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 11,
    paddingHorizontal: 8,
    borderRadius: 12,
    borderWidth: 1.2,
    gap: 6,
  },
  paymentOptionText: {
    fontSize: 12.5,
    fontWeight: '700',
  },
  khataSummaryCard: {
    backgroundColor: '#FFF5F5',
    borderWidth: 1,
    borderColor: '#FECACA',
    borderRadius: 12,
    padding: 12,
    marginBottom: 12,
  },
  khataRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 3,
  },
  khataLabel: {
    fontSize: 12.5,
    color: '#64748B',
    fontWeight: '600',
  },
  khataValue: {
    fontSize: 12.5,
    color: '#1E293B',
    fontWeight: '700',
  },
  khataDivider: {
    borderTopWidth: 1,
    borderTopColor: '#FCA5A5',
    marginTop: 6,
    paddingTop: 6,
  },
  khataBoldLabel: {
    fontSize: 13,
    fontWeight: '800',
    color: '#991B1B',
  },
  khataBoldValue: {
    fontSize: 14,
    fontWeight: '900',
    color: '#DC2626',
  },
  paidRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    marginBottom: 4,
  },
  paidLabelRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
  },
  pendingDisplayBox: {
    height: 46,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#E2E8F0',
    backgroundColor: '#F8FAFC',
    justifyContent: 'center',
    paddingHorizontal: 12,
    marginTop: 4,
  },
  pendingDisplayText: {
    fontSize: 14.5,
    fontWeight: '800',
    color: '#1E293B',
  },
  makeBillBtn: {
    marginTop: 8,
  },
  clearCartBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 10,
    backgroundColor: '#FEF2F2',
  },
  clearCartText: {
    fontSize: 12.5,
    fontWeight: '700',
    color: '#EF4444',
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.5)',
    justifyContent: 'center',
    padding: 18,
  },
  modalContent: {
    borderRadius: 18,
    padding: 18,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  modalTitle: {
    fontSize: 17,
    fontWeight: '800',
  },
  customerOptionRow: {
    paddingVertical: 11,
    paddingHorizontal: 8,
    borderBottomWidth: 1,
    borderRadius: 8,
  },
  customerOptionName: {
    fontSize: 14,
    fontWeight: '700',
  },
  modalActions: {
    flexDirection: 'row',
    marginTop: 12,
  },
});

export default PosBillingView;
