import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { getStoreModule } from '../../stores/storeResolver';
import { Button } from '../common/Button';
import { TableSkeleton } from '../common';

export const PartnerManager = ({ defaultSubTab = 'customers' }) => {
  const { storeType } = useAuth();
  const storeApi = useMemo(() => getStoreModule(storeType || 'grocery').storeApi, [storeType]);
  const [activeTab, setActiveTab] = useState(defaultSubTab); // 'customers' | 'suppliers'
  const [customers, setCustomers] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(true);

  const [showAddModal, setShowAddModal] = useState(false);
  const [name, setName] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [address, setAddress] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    setActiveTab(defaultSubTab);
  }, [defaultSubTab]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [custRes, supRes] = await Promise.all([
        storeApi.customer.list({ limit: 200 }).catch(() => ({ items: [] })),
        storeApi.supplier.list({ limit: 200 }).catch(() => ({ items: [] })),
      ]);
      const custList = (Array.isArray(custRes?.items) ? custRes.items : Array.isArray(custRes) ? custRes : []).map((c) => ({
        ...c,
        total_purchases: Number(c.total_purchases ?? c.total_amount ?? 0),
        outstanding_balance: Number(c.outstanding_balance ?? c.pending_bill_amount ?? c.balance ?? 0),
      }));
      const supList = (Array.isArray(supRes?.items) ? supRes.items : Array.isArray(supRes) ? supRes : []).map((s) => ({
        ...s,
        name: s.name || s.seller_name || s.store_name,
        company_name: s.company_name || s.store_name,
        balance_payable: Number(s.balance_payable ?? s.pending_payment ?? 0),
      }));
      setCustomers(custList);
      setSuppliers(supList);
    } catch {
      setErrorMsg('Failed to load partners');
    } finally {
      setLoading(false);
    }
  }, [storeApi]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleAddSubmit = async (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    setErrorMsg('');
    try {
      if (activeTab === 'customers') {
        await storeApi.customer.create({
          name: name.trim(),
          phone: phone.trim() || '',
          email: email.trim() || null,
          address: address.trim() || null
        });
        setStatusMsg(`Customer "${name}" added!`);
      } else {
        await storeApi.supplier.create({
          seller_name: name.trim(),
          store_name: companyName.trim() || name.trim(),
          phone: phone.trim() || '',
          email: email.trim() || null,
          address: address.trim() || null
        });
        setStatusMsg(`Supplier "${name}" added!`);
      }
      setShowAddModal(false);
      setName('');
      setCompanyName('');
      setPhone('');
      setEmail('');
      setAddress('');
      await loadData();
    } catch (err) {
      setErrorMsg(err.message || 'Operation failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="partner-manager">
      <div className="d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3 mb-4">
        <div>
          <h4 className="fw-bold mb-1 text-dark">Customer & Supplier Directory (CRM)</h4>
          <p className="text-muted small mb-0">
            Maintain contact lists, purchase histories, and credit records for clients & vendors.
          </p>
        </div>
        <div className="d-flex gap-2">
          <div className="btn-group">
            <button
              type="button"
              className={`btn btn-sm ${activeTab === 'customers' ? 'btn-primary' : 'btn-outline-secondary'}`}
              onClick={() => setActiveTab('customers')}
            >
              Customers ({customers.length})
            </button>
            <button
              type="button"
              className={`btn btn-sm ${activeTab === 'suppliers' ? 'btn-primary' : 'btn-outline-secondary'}`}
              onClick={() => setActiveTab('suppliers')}
            >
              Suppliers ({suppliers.length})
            </button>
          </div>
          <Button variant="primary" size="sm" onClick={() => setShowAddModal(true)}>
            + Add {activeTab === 'customers' ? 'Customer' : 'Supplier'}
          </Button>
        </div>
      </div>

      {statusMsg && (
        <div className="alert alert-success py-2 px-3 small mb-3">
          ✓ {statusMsg}
        </div>
      )}
      {errorMsg && (
        <div className="alert alert-danger py-2 px-3 small mb-3">
          ⚠️ {errorMsg}
        </div>
      )}

      {loading ? (
        <TableSkeleton rows={8} columns={5} />
      ) : activeTab === 'customers' ? (
        <div className="table-responsive bg-white rounded-3 border shadow-sm">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th style={{ fontSize: '13px' }}>Customer Name</th>
                <th style={{ fontSize: '13px' }}>Phone</th>
                <th style={{ fontSize: '13px' }}>Email</th>
                <th style={{ fontSize: '13px' }}>Total Purchases</th>
                <th style={{ fontSize: '13px' }}>Outstanding Balance</th>
              </tr>
            </thead>
            <tbody>
              {customers.length === 0 ? (
                <tr>
                  <td colSpan="5" className="text-center py-4 text-muted small">
                    No customers registered yet.
                  </td>
                </tr>
              ) : (
                customers.map((c) => (
                  <tr key={c.id}>
                    <td className="fw-bold text-dark">{c.name}</td>
                    <td>{c.phone || '—'}</td>
                    <td className="small text-muted">{c.email || '—'}</td>
                    <td className="fw-semibold text-primary">
                      ${Number(c.total_purchases || 0).toFixed(2)}
                    </td>
                    <td>
                      <span className={`small ${c.outstanding_balance > 0 ? 'text-danger fw-bold' : 'text-muted'}`}>
                        ${Number(c.outstanding_balance || 0).toFixed(2)}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="table-responsive bg-white rounded-3 border shadow-sm">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th style={{ fontSize: '13px' }}>Contact Person</th>
                <th style={{ fontSize: '13px' }}>Company Name</th>
                <th style={{ fontSize: '13px' }}>Phone</th>
                <th style={{ fontSize: '13px' }}>Email</th>
                <th style={{ fontSize: '13px' }}>Balance Payable</th>
              </tr>
            </thead>
            <tbody>
              {suppliers.length === 0 ? (
                <tr>
                  <td colSpan="5" className="text-center py-4 text-muted small">
                    No suppliers registered yet.
                  </td>
                </tr>
              ) : (
                suppliers.map((s) => (
                  <tr key={s.id}>
                    <td className="fw-bold text-dark">{s.name}</td>
                    <td>{s.company_name || '—'}</td>
                    <td>{s.phone || '—'}</td>
                    <td className="small text-muted">{s.email || '—'}</td>
                    <td>
                      <span className={`small ${s.balance_payable > 0 ? 'text-danger fw-bold' : 'text-muted'}`}>
                        ${Number(s.balance_payable || 0).toFixed(2)}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Add Partner Modal */}
      {showAddModal && (
        <div
          className="modal show d-block"
          style={{ backgroundColor: 'rgba(0,0,0,0.5)', backdropFilter: 'blur(2px)' }}
        >
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content shadow border-0">
              <div className="modal-header">
                <h5 className="modal-title fw-bold">
                  Add New {activeTab === 'customers' ? 'Customer' : 'Supplier'}
                </h5>
                <button
                  type="button"
                  className="btn-close"
                  onClick={() => setShowAddModal(false)}
                ></button>
              </div>
              <form onSubmit={handleAddSubmit}>
                <div className="modal-body">
                  <div className="mb-3">
                    <label className="form-label small fw-semibold text-secondary mb-1">
                      {activeTab === 'customers' ? 'Customer Full Name *' : 'Contact Person Name *'}
                    </label>
                    <input
                      type="text"
                      className="form-control form-control-sm"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      required
                    />
                  </div>

                  {activeTab === 'suppliers' && (
                    <div className="mb-3">
                      <label className="form-label small fw-semibold text-secondary mb-1">
                        Company / Entity Name
                      </label>
                      <input
                        type="text"
                        className="form-control form-control-sm"
                        value={companyName}
                        onChange={(e) => setCompanyName(e.target.value)}
                      />
                    </div>
                  )}

                  <div className="row g-2 mb-3">
                    <div className="col-6">
                      <label className="form-label small fw-semibold text-secondary mb-1">
                        Phone Number
                      </label>
                      <input
                        type="tel"
                        className="form-control form-control-sm"
                        value={phone}
                        onChange={(e) => setPhone(e.target.value)}
                      />
                    </div>
                    <div className="col-6">
                      <label className="form-label small fw-semibold text-secondary mb-1">
                        Email Address
                      </label>
                      <input
                        type="email"
                        className="form-control form-control-sm"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                      />
                    </div>
                  </div>

                  <div className="mb-3">
                    <label className="form-label small fw-semibold text-secondary mb-1">
                      Billing / Physical Address
                    </label>
                    <input
                      type="text"
                      className="form-control form-control-sm"
                      value={address}
                      onChange={(e) => setAddress(e.target.value)}
                    />
                  </div>
                </div>
                <div className="modal-footer">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setShowAddModal(false)}
                  >
                    Cancel
                  </Button>
                  <Button type="submit" variant="primary" disabled={submitting}>
                    {submitting ? 'Saving...' : 'Save Partner'}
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

export default PartnerManager;

