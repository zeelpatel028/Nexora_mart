/**
 * Navigation Types & Screen Param Lists
 * Strictly typed for React Navigation v6 Native Stack & Bottom Tabs
 */
import { NavigatorScreenParams, CompositeNavigationProp } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { BottomTabNavigationProp } from '@react-navigation/bottom-tabs';

export type MainTabParamList = {
  EmployeeHomeTab: undefined;
  DashboardTab: undefined;
  CustomerTab: { openAdd?: boolean } | undefined;
  PosTab: undefined;
  ProductsTab: undefined;
  MoreTab: undefined;
};

export type RootStackParamList = {
  Splash: undefined;
  Login: undefined;
  Register: undefined;
  ForgotPassword: undefined;
  MainTabs: NavigatorScreenParams<MainTabParamList> | undefined;

  // Product & Inventory Screens
  ProductList: undefined;
  ProductInventory?: undefined;
  ProductDetail: { productId: string | number };
  AddProduct?: { categoryId?: number };
  EditProduct: { productId: string | number };

  // Inventory Screens
  Inventory: undefined;

  // Orders & POS Screens
  PosBilling: undefined;
  SalesList: undefined;
  SaleDetail: { saleId: number };
  Invoice: { invoiceId?: number; saleId?: number; invoiceData?: any };

  // Purchase Screens
  PurchaseList: undefined;
  CreatePurchase: undefined;
  PurchaseOrder?: undefined;

  // Partner Screens
  CustomerList: { openAdd?: boolean } | undefined;
  CustomerDetail: { customerId: number; customerName?: string };
  SupplierList: { openAdd?: boolean } | undefined;
  SupplierDetail: { supplierId: number; supplierName?: string };
  AddSupplier?: { openAdd?: boolean };

  // Khata & Ledger
  Khata: undefined;

  // Reports & Analytics
  Reports: undefined;
  DownloadReports: { period?: string; startDate?: string; endDate?: string } | undefined;
  InventoryValuation: undefined;

  // Finance
  Finance: undefined;

  // Employee Management & Portal
  EmployeeManagement: undefined;
  EmployeeDetail: { employeeId: number };
  EmployeeDashboard: undefined;

  // Profile & Settings
  Profile: undefined;
  StoreInfo: { section?: 'owner' | 'store' | 'address' | 'bank' | 'gst' } | undefined;
  Settings: undefined;
  InvoiceTemplate: undefined;
  AccountDetail: undefined;
  PrivacyPolicy: undefined;
};

export type RootStackNavProp = NativeStackNavigationProp<RootStackParamList>;
export type MainTabNavProp = BottomTabNavigationProp<MainTabParamList>;

/**
 * Composite Navigation Props for screens housed inside MainTabs
 * Enables type-safe navigation to sibling tabs as well as root stack screens
 */
export type DashboardScreenNavigationProp = CompositeNavigationProp<
  BottomTabNavigationProp<MainTabParamList, 'DashboardTab'>,
  NativeStackNavigationProp<RootStackParamList>
>;

export type MoreScreenNavigationProp = CompositeNavigationProp<
  BottomTabNavigationProp<MainTabParamList, 'MoreTab'>,
  NativeStackNavigationProp<RootStackParamList>
>;

export type PosScreenNavigationProp = CompositeNavigationProp<
  BottomTabNavigationProp<MainTabParamList, 'PosTab'>,
  NativeStackNavigationProp<RootStackParamList>
>;

export type ProductsScreenNavigationProp = CompositeNavigationProp<
  BottomTabNavigationProp<MainTabParamList, 'ProductsTab'>,
  NativeStackNavigationProp<RootStackParamList>
>;

export type CustomersScreenNavigationProp = CompositeNavigationProp<
  BottomTabNavigationProp<MainTabParamList, 'CustomerTab'>,
  NativeStackNavigationProp<RootStackParamList>
>;

