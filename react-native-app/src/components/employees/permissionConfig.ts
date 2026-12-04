import { EmployeePermissionsMap, PermissionAction, PermissionModule } from '../../api/types';

export interface PermissionModuleMeta {
  key: PermissionModule;
  label: string;
  description: string;
  color: string;
}

export const PERMISSION_MODULES_META: PermissionModuleMeta[] = [
  {
    key: 'dashboard',
    label: 'Dashboard',
    description: 'Store home overview & KPIs',
    color: '#F57C00',
  },
  {
    key: 'billing',
    label: 'Billing & Invoices',
    description: 'POS billing, sales list & invoices',
    color: '#8B5CF6',
  },
  {
    key: 'products',
    label: 'Products & Stock',
    description: 'Catalog, stock levels & adjustments',
    color: '#2196F3',
  },
  {
    key: 'customers',
    label: 'Customers & Khata',
    description: 'Customer accounts, ledger & payments',
    color: '#2EAD64',
  },
  {
    key: 'suppliers',
    label: 'Suppliers & Purchases',
    description: 'Supplier directory & purchase orders',
    color: '#F57C00',
  },
  {
    key: 'reports',
    label: 'Reports & Analytics',
    description: 'Sales reports & inventory valuation',
    color: '#00897B',
  },
  {
    key: 'expenses',
    label: 'Expenses & Finance',
    description: 'Store expenses & payment logs',
    color: '#E53935',
  },
  {
    key: 'settings',
    label: 'Store Settings',
    description: 'Store preferences, prefixes & templates',
    color: '#64748B',
  },
];

export const PERMISSION_ACTIONS_META: { key: PermissionAction; label: string }[] = [
  { key: 'view', label: 'View' },
  { key: 'add', label: 'Add' },
  { key: 'update', label: 'Update' },
  { key: 'delete', label: 'Delete' },
];

export function createEmptyPermissions(): EmployeePermissionsMap {
  return {
    dashboard: { view: false, add: false, update: false, delete: false },
    billing: { view: false, add: false, update: false, delete: false },
    products: { view: false, add: false, update: false, delete: false },
    customers: { view: false, add: false, update: false, delete: false },
    suppliers: { view: false, add: false, update: false, delete: false },
    reports: { view: false, add: false, update: false, delete: false },
    expenses: { view: false, add: false, update: false, delete: false },
    settings: { view: false, add: false, update: false, delete: false },
  };
}

export function getPresetPermissions(
  preset: 'cashier' | 'manager' | 'inventory' | 'view_only' | 'clear'
): EmployeePermissionsMap {
  const base = createEmptyPermissions();
  if (preset === 'clear') return base;

  if (preset === 'cashier') {
    base.dashboard.view = true;
    base.billing = { view: true, add: true, update: false, delete: false };
    base.products = { view: true, add: false, update: false, delete: false };
    base.customers = { view: true, add: true, update: true, delete: false };
    return base;
  }

  if (preset === 'inventory') {
    base.dashboard.view = true;
    base.products = { view: true, add: true, update: true, delete: false };
    base.suppliers = { view: true, add: true, update: true, delete: false };
    return base;
  }

  if (preset === 'view_only') {
    (Object.keys(base) as PermissionModule[]).forEach((m) => {
      if (m !== 'settings') base[m].view = true;
    });
    return base;
  }

  if (preset === 'manager') {
    (Object.keys(base) as PermissionModule[]).forEach((m) => {
      base[m] = {
        view: true,
        add: m !== 'settings',
        update: true,
        delete: false,
      };
    });
    return base;
  }

  return base;
}

export function countGrantedModules(perms?: EmployeePermissionsMap | null): number {
  if (!perms) return 0;
  return (Object.keys(perms) as PermissionModule[]).filter((m) => {
    const p = perms[m];
    return p && (p.view || p.add || p.update || p.delete);
  }).length;
}
