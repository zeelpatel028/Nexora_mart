import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { useAuth } from '../../navigation/context/AuthContext';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';
import { PermissionAction, PermissionModule } from '../../api/types';
import AppHeader from '../../stores/grocery/grocery_components/components/layout/AppHeader';
import AppButton from '../../stores/grocery/grocery_components/components/common/AppButton';
import AppIcon from '../../stores/grocery/grocery_components/components/icons/AppIcon';

export interface RoutePermissionRule {
  ownerOnly?: boolean;
  module?: PermissionModule;
  action?: PermissionAction;
}

export function withRoutePermissionGuard<P extends object>(
  WrappedComponent: React.ComponentType<P>,
  rule?: RoutePermissionRule
): React.FC<P> {
  const GuardedScreen: React.FC<P> = (props) => {
    const navigation = useNavigation<any>();
    const { isOwner, hasPermission } = useAuth();
    const { colors, brandColors, isDark } = useTheme();

    const allowed = (() => {
      if (!rule) return true;
      if (isOwner) return true;
      if (rule.ownerOnly) return false;
      if (rule.module) return hasPermission(rule.module, rule.action || 'view');
      return true;
    })();

    if (allowed) {
      return <WrappedComponent {...props} />;
    }

    return (
      <View style={[styles.root, { backgroundColor: colors.background }]}>
        <AppHeader title="Access Restricted" showBack />
        <View style={styles.center}>
          <View
            style={[
              styles.iconBox,
              { backgroundColor: isDark ? '#3B191B' : '#FFEBEE' },
            ]}
          >
            <AppIcon name="lock" size={32} color="#E53935" />
          </View>
          <Text style={[styles.title, { color: colors.textPrimary }]}>
            Permission Required
          </Text>
          <Text style={[styles.desc, { color: colors.textSecondary }]}>
            {rule?.ownerOnly
              ? 'This section is restricted to the store owner.'
              : 'You do not have permission to access this feature. Contact your store owner.'}
          </Text>
          <View style={{ width: 200, marginTop: 18 }}>
            <AppButton
              title="Back to Workspace"
              onPress={() => {
                if (navigation.canGoBack()) navigation.goBack();
                else navigation.navigate('MainTabs');
              }}
              style={{ backgroundColor: brandColors.primaryOrange }}
            />
          </View>
        </View>
      </View>
    );
  };

  return GuardedScreen;
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 28,
  },
  iconBox: {
    width: 68,
    height: 68,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 14,
  },
  title: { fontSize: 19, fontWeight: '900', marginBottom: 8 },
  desc: { fontSize: 13.5, textAlign: 'center', lineHeight: 20 },
});

export default withRoutePermissionGuard;
