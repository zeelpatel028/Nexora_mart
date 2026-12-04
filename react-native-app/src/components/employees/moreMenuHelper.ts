import { PermissionAction, PermissionModule } from '../../api/types';

export interface MoreMenuSectionLike {
  id: string;
  title: string;
  items: Array<{
    id: string;
    title: string;
    icon: any;
    color: string;
    tintBg: string;
    target: any;
    isDanger?: boolean;
  }>;
}

const ITEM_PERMISSION_MAP: Record<
  string,
  { ownerOnly?: boolean; module?: PermissionModule; action?: PermissionAction }
> = {
  home_dash: { module: 'dashboard', action: 'view' },
  customer: { module: 'customers', action: 'view' },
  make_bill: { module: 'billing', action: 'add' },
  view_bills: { module: 'billing', action: 'view' },
  products: { module: 'products', action: 'view' },
  add_product: { module: 'products', action: 'add' },
  inventory: { module: 'products', action: 'view' },
  supplier_dir: { module: 'suppliers', action: 'view' },
  purchase_orders: { module: 'suppliers', action: 'view' },
  store_expenses: { module: 'expenses', action: 'view' },
  sales_reports: { module: 'reports', action: 'view' },
  inventory_val: { module: 'reports', action: 'view' },
  store_info: { ownerOnly: true },
  account_details: { ownerOnly: true },
  employee_management: { ownerOnly: true },
  app_settings: { module: 'settings', action: 'view' },
};

export function filterAndAugmentMoreSections<T extends MoreMenuSectionLike>(
  sections: T[],
  opts: {
    isOwner: boolean;
    isEmployee: boolean;
    hasPermission: (mod: PermissionModule, act?: PermissionAction) => boolean;
    isDark: boolean;
  }
): T[] {
  const { isOwner, isEmployee, hasPermission, isDark } = opts;

  if (isOwner) {
    return sections.map((sec) => {
      if (sec.id === 'sec_store') {
        const hasEmp = sec.items.some((i) => i.id === 'employee_management');
        if (!hasEmp) {
          const empItem = {
            id: 'employee_management',
            title: 'Employees & Staff',
            icon: 'customers',
            color: '#F57C00',
            tintBg: isDark ? '#3D240E' : '#FFF3E0',
            target: { type: 'stack', screen: 'EmployeeManagement' },
          };
          return { ...sec, items: [empItem, ...sec.items] };
        }
      }
      return sec;
    });
  }

  if (!isEmployee) return sections;

  const myWorkSection: MoreMenuSectionLike = {
    id: 'sec_employee_portal',
    title: 'My Workspace',
    items: [
      {
        id: 'employee_dashboard',
        title: 'My Profile, Salary & Leaves',
        icon: 'user',
        color: '#F57C00',
        tintBg: isDark ? '#3D240E' : '#FFF3E0',
        target: { type: 'tab', screen: 'EmployeeHomeTab' },
      },
    ],
  };

  const filtered = sections
    .map((sec) => ({
      ...sec,
      items: sec.items.filter((item) => {
        const rule = ITEM_PERMISSION_MAP[item.id];
        if (!rule) return true;
        if (rule.ownerOnly) return false;
        if (rule.module) return hasPermission(rule.module, rule.action || 'view');
        return true;
      }),
    }))
    .filter((sec) => sec.items.length > 0);

  return [myWorkSection as T, ...filtered];
}
