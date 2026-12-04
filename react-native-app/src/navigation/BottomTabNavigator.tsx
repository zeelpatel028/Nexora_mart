import React, { useMemo } from 'react';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { MainTabParamList } from './types';
import { useStore } from './context/StoreContext';
import { useAuth } from './context/AuthContext';
import { getStoreModule } from './storeResolver';
import FloatingTabBar from './components/FloatingTabBar';
import { withTabTransition } from './components/AnimatedTabScreen';
import EmployeeDashboardScreen from '../components/employees/EmployeeDashboardScreen';

const Tab = createBottomTabNavigator<MainTabParamList>();

export const BottomTabNavigator: React.FC = () => {
  const { storeType } = useStore();
  const { isEmployee, hasPermission } = useAuth();

  const tabScreens = useMemo(() => {
    const mod = getStoreModule(storeType);
    return {
      EmployeeHomeTab: withTabTransition(EmployeeDashboardScreen),
      DashboardTab: withTabTransition(mod.getScreen('DashboardTab')),
      CustomerTab: withTabTransition(mod.getScreen('CustomerTab')),
      PosTab: withTabTransition(mod.getScreen('PosTab')),
      ProductsTab: withTabTransition(mod.getScreen('ProductsTab')),
      MoreTab: withTabTransition(mod.getScreen('MoreTab')),
    };
  }, [storeType]);

  const showCustomerTab = !isEmployee || hasPermission('customers', 'view');
  const showPosTab = !isEmployee || hasPermission('billing', 'add') || hasPermission('billing', 'view');
  const showProductsTab = !isEmployee || hasPermission('products', 'view');

  return (
    <Tab.Navigator
      key={isEmployee ? 'employee-tabs' : 'owner-tabs'}
      initialRouteName={isEmployee ? 'EmployeeHomeTab' : 'DashboardTab'}
      backBehavior="initialRoute"
      detachInactiveScreens={false}
      tabBar={(props) => <FloatingTabBar {...props} />}
      screenOptions={{
        headerShown: false,
        lazy: true,
      }}
    >
      {isEmployee ? (
        <Tab.Screen
          name="EmployeeHomeTab"
          component={tabScreens.EmployeeHomeTab}
          options={{ tabBarLabel: 'My Work', tabBarAccessibilityLabel: 'Employee Workspace Tab' }}
        />
      ) : (
        <Tab.Screen
          name="DashboardTab"
          component={tabScreens.DashboardTab}
          options={{ tabBarLabel: 'Home', tabBarAccessibilityLabel: 'Home Dashboard Tab' }}
        />
      )}
      {showCustomerTab && (
        <Tab.Screen
          name="CustomerTab"
          component={tabScreens.CustomerTab}
          options={{ tabBarLabel: 'Customer', tabBarAccessibilityLabel: 'Customer Tab' }}
        />
      )}
      {showPosTab && (
        <Tab.Screen
          name="PosTab"
          component={tabScreens.PosTab}
          options={{ tabBarLabel: 'Make Bill', tabBarAccessibilityLabel: 'Make Bill Tab' }}
        />
      )}
      {showProductsTab && (
        <Tab.Screen
          name="ProductsTab"
          component={tabScreens.ProductsTab}
          options={{ tabBarLabel: 'Products', tabBarAccessibilityLabel: 'Products Tab' }}
        />
      )}
      <Tab.Screen
        name="MoreTab"
        component={tabScreens.MoreTab}
        options={{ tabBarLabel: 'More', tabBarAccessibilityLabel: 'More Tab' }}
      />
    </Tab.Navigator>
  );
};

export const MainTabNavigator = BottomTabNavigator;
export default BottomTabNavigator;
