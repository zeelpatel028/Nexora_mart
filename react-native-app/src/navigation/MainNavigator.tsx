import React, { useMemo } from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { RootStackParamList } from './types';
import { useStore } from './context/StoreContext';
import { getStoreModule } from './storeResolver';
import BottomTabNavigator from './BottomTabNavigator';
import {
  RoutePermissionRule,
  withRoutePermissionGuard,
} from '../components/employees/ScreenPermissionGuard';

const Stack = createNativeStackNavigator<RootStackParamList>();

const STACK_ROUTES: (keyof RootStackParamList)[] = [
  'PosBilling',
  'ProductList',
  'Inventory',
  'ProductDetail',
  'AddProduct',
  'EditProduct',
  'SalesList',
  'SaleDetail',
  'Invoice',
  'PurchaseList',
  'PurchaseOrder',
  'CreatePurchase',
  'CustomerList',
  'CustomerDetail',
  'Khata',
  'SupplierList',
  'SupplierDetail',
  'AddSupplier',
  'Reports',
  'DownloadReports',
  'InventoryValuation',
  'Finance',
  'EmployeeManagement',
  'EmployeeDetail',
  'EmployeeDashboard',
  'Profile',
  'StoreInfo',
  'Settings',
  'InvoiceTemplate',
  'AccountDetail',
  'PrivacyPolicy',
];

const ROUTE_PERMISSION_RULES: Partial<Record<keyof RootStackParamList, RoutePermissionRule>> = {
  EmployeeManagement: { ownerOnly: true },
  EmployeeDetail: { ownerOnly: true },
  StoreInfo: { ownerOnly: true },
  AccountDetail: { ownerOnly: true },
  PosBilling: { module: 'billing', action: 'add' },
  SalesList: { module: 'billing', action: 'view' },
  SaleDetail: { module: 'billing', action: 'view' },
  Invoice: { module: 'billing', action: 'view' },
  ProductList: { module: 'products', action: 'view' },
  Inventory: { module: 'products', action: 'view' },
  ProductDetail: { module: 'products', action: 'view' },
  AddProduct: { module: 'products', action: 'add' },
  EditProduct: { module: 'products', action: 'update' },
  CustomerList: { module: 'customers', action: 'view' },
  CustomerDetail: { module: 'customers', action: 'view' },
  Khata: { module: 'customers', action: 'view' },
  SupplierList: { module: 'suppliers', action: 'view' },
  SupplierDetail: { module: 'suppliers', action: 'view' },
  PurchaseList: { module: 'suppliers', action: 'view' },
  PurchaseOrder: { module: 'suppliers', action: 'view' },
  AddSupplier: { module: 'suppliers', action: 'add' },
  CreatePurchase: { module: 'suppliers', action: 'add' },
  Reports: { module: 'reports', action: 'view' },
  DownloadReports: { module: 'reports', action: 'view' },
  InventoryValuation: { module: 'reports', action: 'view' },
  Finance: { module: 'expenses', action: 'view' },
  Settings: { module: 'settings', action: 'view' },
  InvoiceTemplate: { module: 'settings', action: 'update' },
};

/**
 * Loads ONLY the authenticated user's store screens dynamically and lazily,
 * wrapping stack routes with role-based permission guards.
 */
export const MainNavigator: React.FC = () => {
  const { storeType } = useStore();

  const screenMap = useMemo(() => {
    const mod = getStoreModule(storeType);
    const map: Record<string, React.ComponentType<any>> = {};
    for (const routeName of STACK_ROUTES) {
      const rawComp = mod.getScreen(routeName);
      const rule = ROUTE_PERMISSION_RULES[routeName];
      map[routeName] = rule ? withRoutePermissionGuard(rawComp, rule) : rawComp;
    }
    return map;
  }, [storeType]);

  return (
    <Stack.Navigator
      initialRouteName="MainTabs"
      screenOptions={{
        headerShown: false,
        animation: 'slide_from_right',
        animationDuration: 200,
        gestureEnabled: true,
      }}
    >
      <Stack.Screen
        name="MainTabs"
        component={BottomTabNavigator}
        options={{ animation: 'fade' }}
      />
      {STACK_ROUTES.map((routeName) => (
        <Stack.Screen
          key={routeName}
          name={routeName}
          component={screenMap[routeName]}
        />
      ))}
    </Stack.Navigator>
  );
};

export default MainNavigator;
