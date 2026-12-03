import React, { useState, useEffect, useCallback, useMemo } from 'react';
import api from '../../services/api';
import { productService, billingService, partnerService, storeService } from '../../services';
import { Button } from '../common/Button';
import { EmptyState } from '../common/EmptyState';
import { ProductListSkeleton } from '../common';

const PAYMENT_METHODS = [
  { id: 'CASH', label: 'Cash' },
  { id: 'UPI', label: 'UPI' },
  { id: 'CARD', label: 'Credit/Debit Card' },
  { id: 'KHATA', label: 'Debit (Khata)' },
];

const VALID_STORE_CODES = ['grocery', 'clothing', 'agro', 'plastic', 'handloom', 'furniture', 'bookstore', 'medical'];

const resolveStoreCode = (store) => {
  const raw = String(
    store?.store_type?.code ||
      store?.store_type?.name ||
      store?.category?.code ||
      store?.category?.name ||
      store?.store_type ||
      ''
  ).toLowerCase();
  if (!raw || raw.includes('grocery') || raw.includes('supermarket')) return 'grocery';
  for (const code of VALID_STORE_CODES) {
    if (raw.includes(code)) return code;
  }
  return 'grocery';
};

const isGroceryStoreObj = (store) => resolveStoreCode(store) === 'grocery';

const getStock = (p) => Number(p?.available_stock ?? p?.current_stock ?? p?.stock_quantity ?? p?.stock ?? 0);
const getPrice = (p) => Number(p?.selling_price_with_tax ?? p?.selling_price ?? p?.mrp ?? 0);
const getGstRate = (p) => Number(p?.selling_gst_rate ?? p?.gst_rate ?? p?.tax_rate ?? 0);
const getCustBal = (c) => Number(c?.pending_bill_amount ?? c?.total_due ?? c?.balance ?? c?.outstanding_balance ?? 0);

export const PointOfSale = ({ initialView = 'terminal' }) => {
  const [products, setProducts] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [isGrocery, setIsGrocery] = useState(false);
  const [storeCode, setStoreCode] = useState('grocery');
  const [search, setSearch] = useState('');
  const [customerSearch, setCustomerSearch] = useState('');
  const [selectedCustomer, setSelectedCustomer] = useState('');
  const [cart, setCart] = useState([]);
  const [paymentMethod, setPaymentMethod] = useState('CASH');
  const [discountAmount, setDiscountAmount] = useState('');
  const [paidAmountInput, setPaidAmountInput] = useState('');
  const [idempotencyKey, setIdempotencyKey] = useState(
    () => `web-bill-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
  );

  // Quick Add Customer Modal
  const [showNewCustModal, setShowNewCustModal] = useState(false);
  const [newCustName, setNewCustName] = useState('');
  const [newCustPhone, setNewCustPhone] = useState('');
  const [creatingCust, setCreatingCust] = useState(false);

  const [recentSales, setRecentSales] = useState([]);
  const [activeTab, setActiveTab] = useState(initialView);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [viewInvoice, setViewInvoice] = useState(null);
  const [returnInvoice, setReturnInvoice] = useState(null);
  const [returnItems, setReturnItems] = useState([]);
  const [returnReason, setReturnReason] = useState('Customer Return');
  const [refundMethod, setRefundMethod] = useState('CASH');
  const [submittingReturn, setSubmittingReturn] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const store = await storeService.getMyStore().catch(() => null);
      const stCode = resolveStoreCode(store);
      const groceryMode = stCode === 'grocery';
      setStoreCode(stCode);
      setIsGrocery(groceryMode);

      if (groceryMode) {
        const [prodRes, custRes, invRes] = await Promise.all([
          api.get('/grocery/products?in_stock_only=true&limit=200').catch(() => ({ items: [] })),
          api.get('/grocery/customers?limit=100').catch(() => []),
          api.get('/grocery/billing/invoices?limit=50').catch(() => ({ items: [] })),
        ]);
        const prodList = Array.isArray(prodRes?.items) ? prodRes.items : Array.isArray(prodRes) ? prodRes : [];
        const inStock = prodList.filter((p) => p?.is_active !== false && getStock(p) > 0);
        setProducts(inStock);
        const custList = Array.isArray(custRes?.items) ? custRes.items : Array.isArray(custRes) ? custRes : [];
        setCustomers(custList);
        const salesList = Array.isArray(invRes?.items) ? invRes.items : Array.isArray(invRes) ? invRes : [];
        setRecentSales(salesList);
      } else {
        const base = `/v1/${stCode}`;
        const [v1Prods, legacyProds, v1Custs, legacyCusts, v1Sales, legacySales] = await Promise.all([
          api.get(`${base}/product?limit=200`).catch(() => ({ items: [] })),
          productService.getProducts({ limit: 200, isActive: true, stockFilter: 'in_stock' }).catch(() => []),
          api.get(`${base}/customer`).catch(() => []),
          partnerService.getCustomers().catch(() => []),
          api.get(`${base}/bill/invoices?limit=50`).catch(() => ({ items: [] })),
          billingService.getSales({ limit: 50 }).catch(() => []),
        ]);
        const storeProdList = Array.isArray(v1Prods?.items) ? v1Prods.items : Array.isArray(v1Prods) ? v1Prods : [];
        const legacyProdList = Array.isArray(legacyProds) ? legacyProds : [];
        const mergedProds = [];
        const seenProds = new Set();
        for (const p of [...storeProdList, ...legacyProdList]) {
          if (p && !seenProds.has(String(p.id))) {
            seenProds.add(String(p.id));
            mergedProds.push(p);
          }
        }
        setProducts(mergedProds.filter((p) => p?.is_active !== false && getStock(p) > 0));
        const storeCustList = Array.isArray(v1Custs?.items) ? v1Custs.items : Array.isArray(v1Custs) ? v1Custs : [];
        const legacyCustList = Array.isArray(legacyCusts) ? legacyCusts : [];
        setCustomers(storeCustList.length > 0 ? storeCustList : legacyCustList);
        const storeSalesList = Array.isArray(v1Sales?.items) ? v1Sales.items : Array.isArray(v1Sales) ? v1Sales : [];
        setRecentSales(storeSalesList.length > 0 ? storeSalesList : Array.isArray(legacySales) ? legacySales : []);
      }
    } catch (err) {
      setErrorMsg('Failed to load catalog or sales history');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Auto-lock paid amount to 0 when Debit (Khata) is selected
  useEffect(() => {
    if (paymentMethod === 'KHATA') {
      setPaidAmountInput('0');
    }
  }, [paymentMethod]);

  const addToCart = (product) => {
    const avail = getStock(product);
    if (avail <= 0) {
      setErrorMsg(`"${product.name}" is out of stock.`);
      return;
    }
    setErrorMsg('');
    setCart((prev) => {
      const existing = prev.find((item) => String(item.product_id) === String(product.id));
      if (existing) {
        if (existing.quantity + 1 > avail) {
          setErrorMsg(`Cannot exceed available stock (${avail} ${existing.unit}) for "${existing.name}".`);
          return prev;
        }
        return prev.map((item) =>
          String(item.product_id) === String(product.id)
            ? {
                ...item,
                quantity: item.quantity + 1,
                available_stock: avail,
                total: (item.quantity + 1) * item.unit_price,
              }
            : item
        );
      }
      const price = getPrice(product);
      return [
        ...prev,
        {
          product_id: String(product.id),
          name: product.name || product.product_name || 'Product',
          unit: product.selling_unit || product.unit || 'pcs',
          unit_price: price,
          gst_rate: getGstRate(product),
          available_stock: avail,
          quantity: 1,
          total: price,
        },
      ];
    });
  };

  const updateQuantity = (productId, delta) => {
    setErrorMsg('');
    setCart((prev) =>
      prev
        .map((item) => {
          if (String(item.product_id) === String(productId)) {
            const newQty = item.quantity + delta;
            if (newQty > item.available_stock) {
              setErrorMsg(`Cannot exceed available stock (${item.available_stock} ${item.unit}) for "${item.name}".`);
              return item;
            }
            return { ...item, quantity: newQty, total: newQty * item.unit_price };
          }
          return item;
        })
        .filter((item) => item.quantity > 0)
    );
  };

  const removeFromCart = (productId) => {
    setCart((prev) => prev.filter((item) => String(item.product_id) !== String(productId)));
  };

  const selectedCustomerObj = useMemo(
    () => customers.find((c) => String(c.id) === String(selectedCustomer)) || null,
    [customers, selectedCustomer]
  );

  const filteredCustomers = useMemo(() => {
    const q = customerSearch.trim().toLowerCase();
    if (!q) return customers;
    return customers.filter(
      (c) =>
        (c.name && c.name.toLowerCase().includes(q)) ||
        (c.phone && c.phone.toLowerCase().includes(q))
    );
  }, [customers, customerSearch]);

  const totals = useMemo(() => {
    let itemsTotal = 0;
    let taxableTotal = 0;
    let taxTotal = 0;

    cart.forEach((item) => {
      const lineTotal = item.quantity * item.unit_price;
      const rate = item.gst_rate || 0;
      const taxable = rate > 0 ? lineTotal / (1 + rate / 100) : lineTotal;
      const tax = lineTotal - taxable;
      itemsTotal += lineTotal;
      taxableTotal += taxable;
      taxTotal += tax;
    });

    const discount = Math.min(Number(discountAmount || 0), itemsTotal);
    const grandTotal = Math.max(0, Math.round((itemsTotal - discount) * 100) / 100);
    const paidAmount =
      paymentMethod === 'KHATA'
        ? 0
        : paidAmountInput.trim() !== ''
        ? Math.min(grandTotal, Math.max(0, Number(paidAmountInput) || 0))
        : grandTotal;
    const remainingAmount = Math.max(0, Math.round((grandTotal - paidAmount) * 100) / 100);
    const prevKhata = selectedCustomerObj ? getCustBal(selectedCustomerObj) : 0;
    const newKhata = paymentMethod === 'KHATA' ? prevKhata + grandTotal : prevKhata + remainingAmount;

    return {
      subtotal: Math.round(taxableTotal * 100) / 100,
      taxTotal: Math.round(taxTotal * 100) / 100,
      discount: Math.round(discount * 100) / 100,
      grandTotal,
      paidAmount,
      remainingAmount,
      prevKhata,
      newKhata,
    };
  }, [cart, discountAmount, paidAmountInput, paymentMethod, selectedCustomerObj]);

  const handleQuickCreateCustomer = async (e) => {
    e.preventDefault();
    if (!newCustName.trim()) return;
    setCreatingCust(true);
    try {
      const payload = {
        name: newCustName.trim(),
        phone: newCustPhone.trim() || '0000000000',
      };
      const created = isGrocery
        ? await api.post('/grocery/customers', payload)
        : await partnerService.createCustomer(payload);
      setCustomers((prev) => [created, ...prev]);
      setSelectedCustomer(String(created.id));
      setShowNewCustModal(false);
      setNewCustName('');
      setNewCustPhone('');
    } catch (err) {
      setErrorMsg(err?.message || 'Failed to add customer');
    } finally {
      setCreatingCust(false);
    }
  };

  const handleCheckout = async (e) => {
    if (e && e.preventDefault) e.preventDefault();
    if (cart.length === 0) {
      setErrorMsg('Bill is empty. Add in-stock products to proceed.');
      return;
    }
    if (paymentMethod === 'KHATA' && !selectedCustomer) {
      setErrorMsg('Debit (Khata) requires selecting a customer.');
      return;
    }

    setSubmitting(true);
    setErrorMsg('');
    setSuccessMsg('');
    try {
      const isKhata = paymentMethod === 'KHATA';
      const paidVal = isKhata ? 0 : totals.paidAmount;
      let result;

      if (isGrocery) {
        const payload = {
          customer_type: isKhata ? 'khata' : 'walk_in',
          customer_id: selectedCustomer ? Number(selectedCustomer) : null,
          walk_in_name: selectedCustomerObj ? selectedCustomerObj.name : 'Walk-in Customer',
          walk_in_phone: selectedCustomerObj?.phone || undefined,
          discount_amount: totals.discount,
          paid_amount: paidVal,
          payment_method: paymentMethod,
          idempotency_key: idempotencyKey,
          items: cart.map((item) => ({
            product_id: String(item.product_id),
            product_name: item.name,
            price_with_tax: item.unit_price,
            gst_rate: item.gst_rate || 0,
            unit: item.unit || 'Piece',
            qty: item.quantity,
          })),
        };
        result = await api.post('/grocery/billing/make-bill', payload);
      } else {
        const payload = {
          customer_type: isKhata ? 'khata' : 'walk_in',
          customer_id: selectedCustomer ? Number(selectedCustomer) : null,
          walk_in_name: selectedCustomerObj ? selectedCustomerObj.name : 'Walk-in Customer',
          walk_in_phone: selectedCustomerObj?.phone || undefined,
          discount_amount: totals.discount,
          paid_amount: paidVal,
          payment_method: paymentMethod,
          idempotency_key: idempotencyKey,
          items: cart.map((item) => ({
            product_id: String(item.product_id),
            product_name: item.name,
            price_with_tax: item.unit_price,
            gst_rate: item.gst_rate || 0,
            unit: item.unit || 'Piece',
            qty: item.quantity,
          })),
        };
        const rawRes = await api.post(`/v1/${storeCode}/bill/make-bill`, payload);
        result = rawRes?.invoice || rawRes;
      }

      const invNo = result?.invoice_number || result?.invoice_code || result?.id;
      setViewInvoice({
        ...result,
        invoice_number: invNo,
        total_amount: result?.grand_total ?? result?.total_amount ?? totals.grandTotal,
        paid_amount: result?.paid_amount ?? paidVal,
        remaining_amount: result?.remaining_amount ?? result?.pending_amount ?? totals.remainingAmount,
        payment_status: String(result?.payment_status || (isKhata ? 'UNPAID' : 'PAID')).toUpperCase(),
      });
      setSuccessMsg(`Bill #${invNo} created successfully!`);
      setCart([]);
      setDiscountAmount('');
      setPaidAmountInput(isKhata ? '0' : '');
      setIdempotencyKey(`web-bill-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`);
      await loadData();
    } catch (err) {
      setErrorMsg(err?.message || 'Checkout failed. Please verify product stock.');
    } finally {
      setSubmitting(false);
    }
  };

  const openInvoiceDetail = async (sale) => {
    try {
      const raw = isGrocery
        ? await api.get(`/grocery/billing/invoices/${sale.id}`)
        : await api.get(`/v1/${storeCode}/bill/invoices/${sale.id}`).catch(() =>
            api.get(`/billing/invoices/${sale.id}`)
          );
      const detail = raw?.invoice || raw;
      setViewInvoice({
        ...detail,
        invoice_number: detail?.invoice_number || detail?.invoice_code,
        total_amount: detail?.grand_total ?? detail?.total_amount ?? 0,
      });
    } catch {
      setViewInvoice(sale);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  const startReturn = async (sale) => {
    try {
      let detail = sale;
      if (!sale.items || sale.items.length === 0) {
        detail = isGrocery
          ? await api.get(`/grocery/billing/invoices/${sale.id}`)
          : await billingService.getSaleDetail(sale.id);
      }
      setReturnInvoice(detail);
      setReturnItems(
        (detail.items || []).map((it) => ({
          product_id: String(it.product_id),
          product_name: it.product_name || `Item #${it.product_id}`,
          original_qty: Number(it.quantity ?? it.qty ?? 1),
          return_qty: 1,
          unit_price: Number(it.unit_price ?? it.price_with_tax ?? 0),
          selected: true,
        }))
      );
      setReturnReason('Customer Return');
      setRefundMethod(detail.payment_method || 'CASH');
    } catch {
      setErrorMsg('Failed to fetch invoice line items for return processing.');
    }
  };

  const handleProcessReturn = async (e) => {
    e.preventDefault();
    const selected = returnItems.filter((i) => i.selected && Number(i.return_qty) > 0);
    if (selected.length === 0) {
      setErrorMsg('Please select at least one item to return.');
      return;
    }

    setSubmittingReturn(true);
    setErrorMsg('');
    try {
      await billingService.createReturn({
        invoice_id: returnInvoice.id,
        items: selected.map((i) => ({
          product_id: i.product_id,
          quantity: Number(i.return_qty),
          unit_price: i.unit_price,
        })),
        reason: returnReason,
        refund_method: refundMethod,
      });
      const refundTotal = selected.reduce((s, i) => s + Number(i.return_qty) * i.unit_price, 0);
      setSuccessMsg(`Return processed successfully! ₹${refundTotal.toLocaleString()} refunded and stock restored.`);
      setReturnInvoice(null);
      if (viewInvoice) setViewInvoice(null);
      await loadData();
    } catch (err) {
      setErrorMsg(err.message || 'Failed to process return.');
    } finally {
      setSubmittingReturn(false);
    }
  };

  const filteredProducts = useMemo(() => {
    const q = search.trim().toLowerCase();
    return products.filter((p) => {
      if (getStock(p) <= 0) return false;
      if (!q) return true;
      return (
        (p.name && p.name.toLowerCase().includes(q)) ||
        (p.product_name && p.product_name.toLowerCase().includes(q)) ||
        (p.product_code && p.product_code.toLowerCase().includes(q)) ||
        (p.sku && p.sku.toLowerCase().includes(q))
      );
    });
  }, [products, search]);

  return (
    <div className="point-of-sale-container">
      {/* Header & View Toggle */}
      <div className="d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3 mb-3">
        <div>
          <h4 className="fw-bold mb-1 text-dark">
            {activeTab === 'terminal' ? 'Make Bill' : 'Bill History'}
          </h4>
          <p className="text-muted small mb-0">
            {activeTab === 'terminal'
              ? 'Fast billing with live stock validation, GST calculation, and Khata support.'
              : 'Review customer invoices, payment status, and receipts.'}
          </p>
        </div>

        <div className="btn-group" role="group">
          <button
            type="button"
            className={`btn btn-sm px-4 fw-bold ${activeTab === 'terminal' ? 'btn-primary' : 'btn-outline-secondary'}`}
            onClick={() => setActiveTab('terminal')}
            style={activeTab === 'terminal' ? { backgroundColor: '#F57C00', borderColor: '#F57C00' } : {}}
          >
            Make Bill
          </button>
          <button
            type="button"
            className={`btn btn-sm px-4 fw-bold ${activeTab === 'history' ? 'btn-primary' : 'btn-outline-secondary'}`}
            onClick={() => setActiveTab('history')}
            style={activeTab === 'history' ? { backgroundColor: '#F57C00', borderColor: '#F57C00' } : {}}
          >
            View Bills ({recentSales.length})
          </button>
        </div>
      </div>

      {successMsg && <div className="alert alert-success py-2 px-3 small mb-3">{successMsg}</div>}
      {errorMsg && <div className="alert alert-danger py-2 px-3 small mb-3">{errorMsg}</div>}

      {activeTab === 'terminal' ? (
        <div className="row g-3">
          {/* Left Column: 2-Column In-Stock Product Selection */}
          <div className="col-12 col-lg-7">
            <div className="bg-white rounded-4 p-3 border shadow-sm">
              <div className="d-flex justify-content-between align-items-center mb-2">
                <h6 className="fw-bold mb-0 text-dark">Available Products</h6>
                <span className="badge rounded-pill" style={{ backgroundColor: '#FFF3E0', color: '#E65100' }}>
                  {filteredProducts.length} in stock
                </span>
              </div>

              <div className="input-group mb-3">
                <input
                  type="text"
                  className="form-control"
                  placeholder="Search in-stock products by name or code..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  style={{ height: '42px', borderRadius: '10px' }}
                />
                {search && (
                  <button
                    className="btn btn-outline-secondary ms-2"
                    type="button"
                    onClick={() => setSearch('')}
                  >
                    Clear
                  </button>
                )}
              </div>

              {/* Scrollable 2-Column Grid (Strictly 2 Products Per Row) */}
              <div
                className="row g-2"
                style={{ maxHeight: '560px', minHeight: '260px', overflowY: 'auto', paddingRight: '4px' }}
              >
                {loading ? (
                  <div className="col-12">
                    <ProductListSkeleton count={8} />
                  </div>
                ) : filteredProducts.length === 0 ? (
                  <div className="col-12 text-center py-5">
                    <div className="p-4 rounded-3 border" style={{ backgroundColor: '#FFFBF5', borderColor: '#FFE0B2' }}>
                      <div className="fw-bold text-dark mb-1">No In-Stock Products Available</div>
                      <div className="text-muted small">
                        {search.trim()
                          ? 'No in-stock products matched your search.'
                          : 'Add products or restock existing inventory to create a bill.'}
                      </div>
                    </div>
                  </div>
                ) : (
                  filteredProducts.map((p) => {
                    const stock = getStock(p);
                    const price = getPrice(p);
                    const unit = p.selling_unit || p.unit || 'pcs';
                    const cartItem = cart.find((c) => String(c.product_id) === String(p.id));
                    const inCartQty = cartItem ? cartItem.quantity : 0;
                    const atLimit = inCartQty >= stock;

                    return (
                      <div key={p.id} className="col-6">
                        <div
                          className="card h-100 p-3 rounded-3 d-flex flex-column justify-content-between"
                          style={{
                            border: inCartQty > 0 ? '1.5px solid #F57C00' : '1px solid #ECEFF5',
                            backgroundColor: '#FFFFFF',
                          }}
                        >
                          <div>
                            <div className="fw-bold text-dark small mb-1" style={{ lineHeight: '1.3' }}>
                              {p.name || p.product_name}
                            </div>
                            <div className="fw-bold mb-1" style={{ color: '#F57C00', fontSize: '15px' }}>
                              ₹{price.toLocaleString('en-IN')}
                            </div>
                            <div className="text-muted" style={{ fontSize: '12px' }}>
                              Stock: {stock} {unit}
                            </div>
                          </div>

                          <div className="mt-2 pt-1">
                            {cartItem ? (
                              <div
                                className="d-flex align-items-center justify-content-between rounded-2 p-1"
                                style={{ backgroundColor: '#FFF3E0' }}
                              >
                                <button
                                  type="button"
                                  className="btn btn-sm bg-white fw-bold px-2 py-0"
                                  style={{ color: '#F57C00' }}
                                  onClick={() => updateQuantity(p.id, -1)}
                                >
                                  -
                                </button>
                                <span className="fw-bold small text-dark">{inCartQty}</span>
                                <button
                                  type="button"
                                  className="btn btn-sm fw-bold px-2 py-0"
                                  disabled={atLimit}
                                  style={{
                                    backgroundColor: atLimit ? '#E2E8F0' : '#F57C00',
                                    color: '#FFFFFF',
                                  }}
                                  onClick={() => updateQuantity(p.id, 1)}
                                >
                                  +
                                </button>
                              </div>
                            ) : (
                              <button
                                type="button"
                                className="btn btn-sm w-100 fw-bold text-white"
                                style={{ backgroundColor: '#F57C00', borderRadius: '8px' }}
                                onClick={() => addToCart(p)}
                              >
                                + Add to Bill
                              </button>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          </div>

          {/* Right Column: Customer, Bill Items, Totals & 4 Payment Methods */}
          <div className="col-12 col-lg-5">
            <div
              className="bg-white rounded-4 p-3 border shadow-sm d-flex flex-column"
              style={{ maxHeight: '700px', overflowY: 'auto' }}
            >
              <div className="d-flex justify-content-between align-items-center pb-2 mb-3 border-bottom">
                <h5 className="fw-bold mb-0 text-dark">Current Bill</h5>
                <span className="badge rounded-pill" style={{ backgroundColor: '#F57C00' }}>
                  {cart.length} items
                </span>
              </div>

              {/* Searchable Customer Selection */}
              <div className="mb-3">
                <div className="d-flex justify-content-between align-items-center mb-1">
                  <label className="form-label small fw-semibold text-secondary mb-0">
                    Customer {paymentMethod === 'KHATA' ? '(Required for Khata)' : '(Optional)'}
                  </label>
                  <button
                    type="button"
                    className="btn btn-link btn-sm p-0 text-decoration-none fw-bold"
                    style={{ color: '#F57C00' }}
                    onClick={() => setShowNewCustModal(true)}
                  >
                    + New Customer
                  </button>
                </div>
                <input
                  type="text"
                  className="form-control form-control-sm mb-1"
                  placeholder="Search customer by name or phone..."
                  value={customerSearch}
                  onChange={(e) => setCustomerSearch(e.target.value)}
                  style={{ borderRadius: '8px' }}
                />
                <select
                  className="form-select form-select-sm"
                  value={selectedCustomer}
                  onChange={(e) => setSelectedCustomer(e.target.value)}
                  style={{ borderRadius: '8px' }}
                >
                  <option value="">Walk-in Customer (No Customer)</option>
                  {filteredCustomers.map((c) => {
                    const bal = getCustBal(c);
                    return (
                      <option key={c.id} value={c.id}>
                        {c.name} {c.phone ? `(${c.phone})` : ''} {bal > 0 ? `• Bal: ₹${bal.toLocaleString('en-IN')}` : ''}
                      </option>
                    );
                  })}
                </select>
              </div>

              {/* Cart Items List */}
              <div className="mb-3" style={{ maxHeight: '220px', overflowY: 'auto' }}>
                {cart.length === 0 ? (
                  <div className="text-center py-4 text-muted small border rounded-3 bg-light">
                    No items in bill. Click "+ Add to Bill" on any product.
                  </div>
                ) : (
                  <ul className="list-group list-group-flush">
                    {cart.map((item) => {
                      const atLimit = item.quantity >= item.available_stock;
                      return (
                        <li
                          key={item.product_id}
                          className="list-group-item px-0 py-2 d-flex justify-content-between align-items-center"
                        >
                          <div style={{ maxWidth: '170px' }}>
                            <div className="fw-semibold small text-dark text-truncate">{item.name}</div>
                            <div className="small text-muted">
                              ₹{item.unit_price.toLocaleString('en-IN')} / {item.unit} • Stock: {item.available_stock}
                            </div>
                          </div>
                          <div className="d-flex align-items-center gap-1">
                            <button
                              type="button"
                              className="btn btn-sm btn-outline-secondary py-0 px-2 rounded-circle"
                              onClick={() => updateQuantity(item.product_id, -1)}
                            >
                              -
                            </button>
                            <span className="fw-bold small px-2">{item.quantity}</span>
                            <button
                              type="button"
                              className="btn btn-sm btn-outline-secondary py-0 px-2 rounded-circle"
                              disabled={atLimit}
                              onClick={() => updateQuantity(item.product_id, 1)}
                            >
                              +
                            </button>
                          </div>
                          <div className="text-end">
                            <div className="fw-bold small text-dark">₹{item.total.toLocaleString('en-IN')}</div>
                            <button
                              type="button"
                              className="btn btn-sm text-danger p-0 small"
                              onClick={() => removeFromCart(item.product_id)}
                            >
                              Remove
                            </button>
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>

              {/* Automatic Subtotal, GST, Discount & Total */}
              <div className="p-3 rounded-3 border mb-3" style={{ backgroundColor: '#FFFBF5', borderColor: '#FFE0B2' }}>
                <div className="d-flex justify-content-between small text-secondary mb-1">
                  <span>Subtotal (Taxable):</span>
                  <span className="fw-semibold text-dark">₹{totals.subtotal.toLocaleString('en-IN')}</span>
                </div>
                <div className="d-flex justify-content-between small text-secondary mb-1">
                  <span>Applicable Tax (GST):</span>
                  <span className="fw-semibold text-dark">₹{totals.taxTotal.toLocaleString('en-IN')}</span>
                </div>
                <div className="d-flex justify-content-between align-items-center small text-secondary mb-2">
                  <span>Discount (₹):</span>
                  <input
                    type="number"
                    min="0"
                    className="form-control form-control-sm text-end"
                    style={{ width: '90px' }}
                    placeholder="0"
                    value={discountAmount}
                    onChange={(e) => setDiscountAmount(e.target.value)}
                  />
                </div>
                <div className="d-flex justify-content-between align-items-center pt-2 border-top">
                  <span className="fw-bold text-dark">Total Bill Amount:</span>
                  <span className="h4 fw-bold mb-0" style={{ color: '#F57C00' }}>
                    ₹{totals.grandTotal.toLocaleString('en-IN')}
                  </span>
                </div>
              </div>

              {/* Exactly 4 Payment Methods */}
              <div className="mb-3">
                <label className="small fw-semibold text-secondary mb-2 d-block">Payment Method:</label>
                <div className="row g-2">
                  {PAYMENT_METHODS.map((m) => (
                    <div key={m.id} className="col-6">
                      <button
                        type="button"
                        className={`btn btn-sm w-100 fw-semibold ${
                          paymentMethod === m.id ? 'text-white' : 'btn-outline-secondary'
                        }`}
                        onClick={() => setPaymentMethod(m.id)}
                        style={
                          paymentMethod === m.id
                            ? { backgroundColor: '#F57C00', borderColor: '#F57C00', borderRadius: '10px' }
                            : { borderRadius: '10px' }
                        }
                      >
                        {m.label}
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              {/* Khata Breakdown OR Paid Amount Input */}
              {paymentMethod === 'KHATA' ? (
                <div className="p-2 px-3 rounded-3 border mb-3 small" style={{ backgroundColor: '#FEF2F2', borderColor: '#FECACA' }}>
                  <div className="d-flex justify-content-between mb-1">
                    <span className="text-secondary">Customer:</span>
                    <span className="fw-bold text-dark">
                      {selectedCustomerObj ? selectedCustomerObj.name : 'Select a customer above'}
                    </span>
                  </div>
                  <div className="d-flex justify-content-between mb-1">
                    <span className="text-secondary">Total Bill Amount:</span>
                    <span className="fw-bold text-dark">₹{totals.grandTotal.toLocaleString('en-IN')}</span>
                  </div>
                  <div className="d-flex justify-content-between mb-1">
                    <span className="text-secondary">Paid Amount:</span>
                    <span className="fw-bold text-danger">₹0 (Khata Credit)</span>
                  </div>
                  <div className="d-flex justify-content-between pt-1 border-top">
                    <span className="fw-bold text-danger">New Outstanding Balance:</span>
                    <span className="fw-bold text-danger">₹{totals.newKhata.toLocaleString('en-IN')}</span>
                  </div>
                </div>
              ) : (
                <div className="row g-2 mb-3">
                  <div className="col-6">
                    <label className="small text-secondary mb-1">Paid Amount (₹)</label>
                    <input
                      type="number"
                      min="0"
                      className="form-control form-control-sm"
                      placeholder={String(totals.grandTotal)}
                      value={paidAmountInput}
                      onChange={(e) => setPaidAmountInput(e.target.value)}
                    />
                  </div>
                  <div className="col-6">
                    <label className="small text-secondary mb-1">Remaining Balance</label>
                    <div className="form-control form-control-sm bg-light fw-bold">
                      ₹{totals.remainingAmount.toLocaleString('en-IN')}
                    </div>
                  </div>
                </div>
              )}

              <Button
                variant="primary"
                className="w-100 py-2 fw-bold"
                disabled={submitting || cart.length === 0}
                onClick={handleCheckout}
                style={{
                  backgroundColor: '#F57C00',
                  borderColor: '#F57C00',
                  borderRadius: '9999px',
                  height: '44px',
                }}
              >
                {submitting
                  ? 'Processing Bill...'
                  : paymentMethod === 'KHATA'
                  ? `Create Khata Bill (₹${totals.grandTotal.toLocaleString('en-IN')})`
                  : `Generate Bill (₹${totals.grandTotal.toLocaleString('en-IN')})`}
              </Button>
            </div>
          </div>
        </div>
      ) : (
        /* View Bills (Sales Invoices History) */
        <div className="table-responsive bg-white rounded-4 border shadow-sm p-3">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th style={{ fontSize: '13px' }}>Bill #</th>
                <th style={{ fontSize: '13px' }}>Date & Time</th>
                <th style={{ fontSize: '13px' }}>Customer</th>
                <th style={{ fontSize: '13px' }}>Payment Mode</th>
                <th style={{ fontSize: '13px' }}>Total Amount</th>
                <th style={{ fontSize: '13px' }}>Status</th>
                <th style={{ fontSize: '13px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {recentSales.length === 0 ? (
                <tr>
                  <td colSpan="7" className="p-0 border-0">
                    <EmptyState
                      type="no-sales"
                      onAction={() => setActiveTab('terminal')}
                      actionLabel="+ Make New Bill"
                    />
                  </td>
                </tr>
              ) : (
                recentSales.map((s) => (
                  <tr key={s.id}>
                    <td className="fw-bold font-monospace" style={{ color: '#F57C00' }}>
                      #{s.invoice_number || s.invoice_code}
                    </td>
                    <td className="small text-muted">
                      {s.created_at || s.sale_date
                        ? new Date(s.created_at || s.sale_date).toLocaleString()
                        : 'N/A'}
                    </td>
                    <td>
                      <span className="fw-semibold text-dark">{s.customer_name || 'Walk-in Customer'}</span>
                    </td>
                    <td>
                      <span className="badge bg-light text-dark border small">
                        {s.payment_method}
                      </span>
                    </td>
                    <td className="fw-bold text-dark">
                      ₹ {Number(s.total_amount ?? s.grand_total ?? 0).toLocaleString('en-IN')}
                    </td>
                    <td>
                      <span
                        className={`badge border small ${
                          String(s.payment_status).toUpperCase() === 'PAID'
                            ? 'bg-success-subtle text-success border-success-subtle'
                            : 'bg-danger-subtle text-danger border-danger-subtle'
                        }`}
                      >
                        {String(s.payment_status || 'PAID').toUpperCase()}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <div className="d-flex justify-content-end gap-2">
                        <button
                          type="button"
                          className="btn btn-sm btn-outline-primary rounded-pill px-3"
                          onClick={() => openInvoiceDetail(s)}
                          style={{ color: '#F57C00', borderColor: '#F57C00' }}
                        >
                          View Receipt
                        </button>
                        {!isGrocery && (
                          <button
                            type="button"
                            className="btn btn-sm btn-outline-danger rounded-pill px-3"
                            onClick={() => startReturn(s)}
                          >
                            Return
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Quick Add Customer Modal */}
      {showNewCustModal && (
        <div
          className="modal show d-block"
          style={{ backgroundColor: 'rgba(0,0,0,0.45)', zIndex: 1090 }}
        >
          <div className="modal-dialog modal-dialog-centered modal-sm">
            <div className="modal-content rounded-4 p-3 border-0 shadow">
              <h6 className="fw-bold mb-3">Add New Customer</h6>
              <form onSubmit={handleQuickCreateCustomer}>
                <div className="mb-2">
                  <label className="small text-secondary mb-1">Customer Name *</label>
                  <input
                    type="text"
                    className="form-control form-control-sm"
                    required
                    value={newCustName}
                    onChange={(e) => setNewCustName(e.target.value)}
                  />
                </div>
                <div className="mb-3">
                  <label className="small text-secondary mb-1">Phone</label>
                  <input
                    type="text"
                    className="form-control form-control-sm"
                    value={newCustPhone}
                    onChange={(e) => setNewCustPhone(e.target.value)}
                  />
                </div>
                <div className="d-flex gap-2">
                  <button
                    type="button"
                    className="btn btn-sm btn-outline-secondary flex-grow-1"
                    onClick={() => setShowNewCustModal(false)}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="btn btn-sm text-white flex-grow-1 fw-bold"
                    style={{ backgroundColor: '#F57C00' }}
                    disabled={creatingCust}
                  >
                    {creatingCust ? 'Saving...' : 'Save'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* Invoice Receipt Modal */}
      {viewInvoice && (
        <div
          className="modal show d-block"
          style={{ backgroundColor: 'rgba(0,0,0,0.5)', backdropFilter: 'blur(2px)', zIndex: 1070 }}
        >
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content shadow border-0 p-4 rounded-4" id="printable-receipt">
              <div className="text-center py-2 border-bottom">
                <h4 className="fw-bold mb-0 text-dark">TULSI MART</h4>
                <p className="text-muted small mb-0">Bill #{viewInvoice.invoice_number}</p>
                <div className="small text-muted font-monospace">
                  {viewInvoice.created_at || viewInvoice.sale_date
                    ? new Date(viewInvoice.created_at || viewInvoice.sale_date).toLocaleString()
                    : new Date().toLocaleString()}
                </div>
              </div>

              <div className="modal-body py-3">
                <div className="d-flex justify-content-between small text-secondary mb-1">
                  <span>Customer:</span>
                  <span className="fw-semibold text-dark">
                    {viewInvoice.customer_name || 'Walk-in Customer'}
                  </span>
                </div>
                <div className="d-flex justify-content-between small text-secondary mb-1">
                  <span>Payment Mode:</span>
                  <span className="fw-semibold text-dark">{viewInvoice.payment_method}</span>
                </div>
                <div className="d-flex justify-content-between small text-secondary mb-3">
                  <span>Payment Status:</span>
                  <span
                    className={`badge border ${
                      String(viewInvoice.payment_status).toUpperCase() === 'PAID'
                        ? 'bg-success-subtle text-success border-success-subtle'
                        : 'bg-danger-subtle text-danger border-danger-subtle'
                    }`}
                  >
                    {viewInvoice.payment_status || 'PAID'}
                  </span>
                </div>

                {/* Items Table */}
                {viewInvoice.items && viewInvoice.items.length > 0 && (
                  <div className="border rounded-3 p-2 mb-3 bg-light">
                    <div className="d-flex justify-content-between small fw-bold text-muted pb-1 border-bottom">
                      <span>Item</span>
                      <span>Qty x Rate</span>
                      <span>Total</span>
                    </div>
                    {viewInvoice.items.map((item, idx) => {
                      const q = Number(item.quantity ?? item.qty ?? 1);
                      const r = Number(item.unit_price ?? item.price_with_tax ?? item.selling_price ?? 0);
                      const t = Number(item.total_price ?? item.line_total ?? item.total_amount ?? q * r);
                      return (
                        <div key={idx} className="d-flex justify-content-between small py-1 border-bottom-dashed">
                          <span className="text-truncate" style={{ maxWidth: '140px' }}>
                            {item.product_name || `Item #${item.product_id}`}
                          </span>
                          <span>{q} × ₹{r.toLocaleString('en-IN')}</span>
                          <span className="fw-semibold">₹{t.toLocaleString('en-IN')}</span>
                        </div>
                      );
                    })}
                  </div>
                )}

                <div className="bg-light p-3 rounded-3 mb-3 small">
                  <div className="d-flex justify-content-between mb-1">
                    <span className="text-muted">Total Bill Amount</span>
                    <span className="fw-bold text-dark">
                      ₹ {Number(viewInvoice.total_amount ?? viewInvoice.grand_total ?? 0).toLocaleString('en-IN')}
                    </span>
                  </div>
                  <div className="d-flex justify-content-between mb-1">
                    <span className="text-muted">Paid Amount</span>
                    <span className="fw-bold text-success">
                      ₹ {Number(viewInvoice.paid_amount ?? 0).toLocaleString('en-IN')}
                    </span>
                  </div>
                  <div className="d-flex justify-content-between pt-1 border-top">
                    <span className="fw-bold text-dark">Remaining Balance</span>
                    <span className="fw-bold text-danger">
                      ₹ {Number(viewInvoice.remaining_amount ?? viewInvoice.pending_amount ?? 0).toLocaleString('en-IN')}
                    </span>
                  </div>
                </div>

                <p className="small text-muted text-center mb-0">
                  Thank you for shopping at Nexora Mart!
                </p>
              </div>

              <div className="modal-footer border-0 pt-0 d-flex gap-2">
                <button
                  type="button"
                  className="btn btn-outline-secondary rounded-pill flex-grow-1"
                  onClick={handlePrint}
                >
                  🖨️ Print Receipt
                </button>
                <button
                  type="button"
                  className="btn btn-outline-danger rounded-pill flex-grow-1"
                  onClick={() => startReturn(viewInvoice)}
                >
                  ↩️ Return Items
                </button>
                <Button
                  variant="primary"
                  className="rounded-pill flex-grow-1 fw-bold"
                  onClick={() => setViewInvoice(null)}
                  style={{ backgroundColor: '#FF6A1A', borderColor: '#FF6A1A' }}
                >
                  Done
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Process Return Modal */}
      {returnInvoice && (
        <div
          className="modal show d-block"
          style={{ backgroundColor: 'rgba(0,0,0,0.5)', backdropFilter: 'blur(3px)', zIndex: 1080 }}
        >
          <div className="modal-dialog modal-dialog-centered modal-lg">
            <div className="modal-content shadow border-0 p-3 rounded-4">
              <div className="modal-header border-0 pb-0">
                <div>
                  <h5 className="fw-bold mb-1 text-danger">↩️ Process Sales Return</h5>
                  <p className="text-muted small mb-0">
                    Invoice #{returnInvoice.invoice_number} • Restores stock in real-time
                  </p>
                </div>
                <button
                  type="button"
                  className="btn-close"
                  onClick={() => setReturnInvoice(null)}
                />
              </div>

              <form onSubmit={handleProcessReturn}>
                <div className="modal-body py-3">
                  <div className="alert alert-light border small text-secondary mb-3">
                    Select the line items being returned, adjust quantities, and specify the refund method.
                    Nexora Mart will automatically increment active stock and record a return ledger entry.
                  </div>

                  <div className="table-responsive border rounded-3 mb-3 bg-white">
                    <table className="table align-middle mb-0">
                      <thead className="table-light small">
                        <tr>
                          <th style={{ width: '40px' }}></th>
                          <th>Product</th>
                          <th>Sold Qty</th>
                          <th style={{ width: '130px' }}>Return Qty</th>
                          <th>Unit Price</th>
                          <th style={{ textAlign: 'right' }}>Refund Subtotal</th>
                        </tr>
                      </thead>
                      <tbody>
                        {returnItems.map((item, idx) => (
                          <tr key={idx} className={item.selected ? '' : 'text-muted bg-light'}>
                            <td>
                              <input
                                type="checkbox"
                                className="form-check-input"
                                checked={item.selected}
                                onChange={(e) => {
                                  const checked = e.target.checked;
                                  setReturnItems((prev) =>
                                    prev.map((it, i) => (i === idx ? { ...it, selected: checked } : it))
                                  );
                                }}
                              />
                            </td>
                            <td className="fw-semibold text-dark">{item.product_name}</td>
                            <td>{item.original_qty}</td>
                            <td>
                              <input
                                type="number"
                                className="form-control form-control-sm"
                                min="1"
                                max={item.original_qty}
                                value={item.return_qty}
                                disabled={!item.selected}
                                onChange={(e) => {
                                  const val = Math.max(1, Math.min(item.original_qty, Number(e.target.value) || 1));
                                  setReturnItems((prev) =>
                                    prev.map((it, i) => (i === idx ? { ...it, return_qty: val } : it))
                                  );
                                }}
                                style={{ width: '90px', borderRadius: '8px' }}
                              />
                            </td>
                            <td>₹{Number(item.unit_price).toLocaleString()}</td>
                            <td style={{ textAlign: 'right' }} className="fw-bold text-danger">
                              ₹{(item.selected ? (Number(item.return_qty) * item.unit_price) : 0).toLocaleString()}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div className="row g-3">
                    <div className="col-md-6">
                      <label className="form-label small fw-semibold text-secondary">
                        Return Reason *
                      </label>
                      <select
                        className="form-select"
                        value={returnReason}
                        onChange={(e) => setReturnReason(e.target.value)}
                        style={{ borderRadius: '12px' }}
                      >
                        <option value="Customer Return">Customer Return (Changed mind)</option>
                        <option value="Defective / Damaged">Defective / Damaged Item</option>
                        <option value="Wrong Item">Wrong Item Sold</option>
                        <option value="Expired">Expired Product</option>
                        <option value="Exchange Adjustment">Exchange Adjustment</option>
                      </select>
                    </div>

                    <div className="col-md-6">
                      <label className="form-label small fw-semibold text-secondary">
                        Refund Method *
                      </label>
                      <select
                        className="form-select"
                        value={refundMethod}
                        onChange={(e) => setRefundMethod(e.target.value)}
                        style={{ borderRadius: '12px' }}
                      >
                        <option value="CASH">Cash Refund</option>
                        <option value="UPI">UPI / Digital Transfer</option>
                        <option value="CARD">Card Reversal</option>
                        <option value="CREDIT_NOTE">Store Credit / Khata Adjustment</option>
                      </select>
                    </div>
                  </div>

                  <div className="mt-3 p-3 bg-danger-subtle text-danger rounded-3 d-flex justify-content-between align-items-center">
                    <div>
                      <div className="small fw-semibold">Total Refund Payable to Customer</div>
                      <div className="small opacity-75">Inventory will be automatically restocked</div>
                    </div>
                    <div className="h4 fw-bold mb-0">
                      ₹{returnItems
                        .filter((i) => i.selected)
                        .reduce((sum, i) => sum + (Number(i.return_qty) * i.unit_price), 0)
                        .toLocaleString()}
                    </div>
                  </div>
                </div>

                <div className="modal-footer border-0 pt-0 d-flex gap-2">
                  <button
                    type="button"
                    className="btn btn-outline-secondary rounded-pill px-4"
                    onClick={() => setReturnInvoice(null)}
                    disabled={submittingReturn}
                  >
                    Cancel
                  </button>
                  <Button
                    type="submit"
                    variant="danger"
                    className="rounded-pill px-4 fw-bold text-white"
                    disabled={submittingReturn}
                    style={{ backgroundColor: '#EF4444', borderColor: '#EF4444' }}
                  >
                    {submittingReturn ? 'Processing Return...' : '↩️ Confirm Return & Refund'}
                  </Button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default PointOfSale;
