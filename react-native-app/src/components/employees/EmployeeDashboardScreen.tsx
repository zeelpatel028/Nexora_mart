import React, { useState, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  ActivityIndicator,
  Modal,
  Alert,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';
import { useFocusEffect } from '../../stores/grocery/grocery_components/hooks/useFocusEffect';
import { useToast } from '../common/ToastProvider';
import { useAuth } from '../../navigation/context/AuthContext';
import employeeService from '../../services/employeeService';
import { EmployeePortalDashboard } from '../../api/types';
import AppButton from '../../stores/grocery/grocery_components/components/common/AppButton';
import AppInput from '../../stores/grocery/grocery_components/components/common/AppInput';
import AppIcon, { IconName } from '../../stores/grocery/grocery_components/components/icons/AppIcon';
import EmptyState from '../../stores/grocery/grocery_components/components/common/EmptyState';
import CalendarDatePicker from '../common/CalendarDatePicker';
import { formatCurrency } from '../../stores/grocery/grocery_components/utils/formatters';

const LEAVE_TYPES = ['casual', 'sick', 'paid', 'unpaid'];

export const EmployeeDashboardScreen: React.FC = () => {
  const navigation = useNavigation<any>();
  const insets = useSafeAreaInsets();
  const { colors, brandColors, isDark, toggleTheme } = useTheme();
  const { showToast } = useToast();
  const { logout, hasPermission, isEmployee } = useAuth();

  const [portal, setPortal] = useState<EmployeePortalDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // Request Leave Modal
  const [showLeaveModal, setShowLeaveModal] = useState(false);
  const [leaveType, setLeaveType] = useState('casual');
  const [startDate, setStartDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [endDate, setEndDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [reason, setReason] = useState('');
  const [submittingLeave, setSubmittingLeave] = useState(false);

  const loadPortal = useCallback(async () => {
    if (!isEmployee) {
      setLoading(false);
      return;
    }
    try {
      const data = await employeeService.getPortalDashboard();
      setPortal(data);
    } catch (err: any) {
      showToast(err?.message || 'Failed to load employee workspace', 'error');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [isEmployee, showToast]);

  useFocusEffect(
    useCallback(() => {
      loadPortal();
    }, [loadPortal])
  );

  const onRefresh = () => {
    setRefreshing(true);
    loadPortal();
  };

  const handleSubmitLeave = async () => {
    if (!startDate.trim() || !endDate.trim()) {
      showToast('Start date and end date are required', 'error');
      return;
    }
    if (!reason.trim() || reason.trim().length < 2) {
      showToast('Please enter a reason for leave', 'error');
      return;
    }
    setSubmittingLeave(true);
    try {
      await employeeService.requestLeave({
        leave_type: leaveType,
        start_date: startDate.trim(),
        end_date: endDate.trim(),
        reason: reason.trim(),
      });
      showToast('Leave request submitted');
      setShowLeaveModal(false);
      setReason('');
      await loadPortal();
    } catch (err: any) {
      showToast(err?.message || 'Failed to submit leave request', 'error');
    } finally {
      setSubmittingLeave(false);
    }
  };

  const handleLogout = () => {
    Alert.alert('Logout', 'Sign out from your employee account?', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Logout', style: 'destructive', onPress: () => logout() },
    ]);
  };

  const permittedShortcuts = useMemo(() => {
    const items: {
      id: string;
      title: string;
      subtitle: string;
      icon: IconName;
      color: string;
      bg: string;
      route: string;
      isTab?: boolean;
    }[] = [];

    if (hasPermission('billing', 'add')) {
      items.push({
        id: 'pos',
        title: 'Create Bill',
        subtitle: 'POS Billing',
        icon: 'billing',
        color: '#8B5CF6',
        bg: isDark ? '#2B1F47' : '#F3EEFF',
        route: 'PosTab',
        isTab: true,
      });
    }
    if (hasPermission('billing', 'view')) {
      items.push({
        id: 'invoices',
        title: 'Bills & Invoices',
        subtitle: 'View sales',
        icon: 'file',
        color: '#8B5CF6',
        bg: isDark ? '#2B1F47' : '#F3EEFF',
        route: 'SalesList',
      });
    }
    if (hasPermission('products', 'view')) {
      items.push({
        id: 'products',
        title: 'Products & Stock',
        subtitle: hasPermission('products', 'update') ? 'Manage stock' : 'View only',
        icon: 'products',
        color: '#2196F3',
        bg: isDark ? '#172C45' : '#E3F2FD',
        route: 'ProductsTab',
        isTab: true,
      });
    }
    if (hasPermission('products', 'add')) {
      items.push({
        id: 'add_prod',
        title: 'Add Product',
        subtitle: 'New item',
        icon: 'plus',
        color: '#2196F3',
        bg: isDark ? '#172C45' : '#E3F2FD',
        route: 'AddProduct',
      });
    }
    if (hasPermission('customers', 'view')) {
      items.push({
        id: 'customers',
        title: 'Customers',
        subtitle: hasPermission('customers', 'add') ? 'Manage Khata' : 'View only',
        icon: 'customers',
        color: '#2EAD64',
        bg: isDark ? '#143624' : '#EAF8F0',
        route: 'CustomerTab',
        isTab: true,
      });
    }
    if (hasPermission('suppliers', 'view')) {
      items.push({
        id: 'suppliers',
        title: 'Suppliers',
        subtitle: 'Vendors & POs',
        icon: 'suppliers',
        color: '#F57C00',
        bg: isDark ? '#3D240E' : '#FFF3E0',
        route: 'SupplierList',
      });
    }
    if (hasPermission('reports', 'view')) {
      items.push({
        id: 'reports',
        title: 'Reports',
        subtitle: 'Sales & stock',
        icon: 'reports',
        color: '#00897B',
        bg: isDark ? '#123330' : '#E0F2F1',
        route: 'Reports',
      });
    }
    if (hasPermission('expenses', 'view')) {
      items.push({
        id: 'expenses',
        title: 'Expenses',
        subtitle: 'Finance log',
        icon: 'expenses',
        color: '#E53935',
        bg: isDark ? '#3B191B' : '#FFEBEE',
        route: 'Finance',
      });
    }
    if (hasPermission('dashboard', 'view')) {
      items.push({
        id: 'store_overview',
        title: 'Store Overview',
        subtitle: 'Store KPIs',
        icon: 'dashboard',
        color: '#F57C00',
        bg: isDark ? '#3D240E' : '#FFF3E0',
        route: 'DashboardTab',
        isTab: true,
      });
    }

    return items;
  }, [hasPermission, isDark]);

  if (!isEmployee) {
    return (
      <View style={[styles.root, { backgroundColor: colors.background }]}>
        <EmptyState title="Employee Portal" description="Sign in with an employee account to view this dashboard." />
      </View>
    );
  }

  const emp = portal?.employee;

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      {/* Orange Top Greeting Header */}
      <View
        style={[
          styles.header,
          {
            paddingTop: (insets.top > 0 ? insets.top + 6 : 12),
            backgroundColor: brandColors.primaryOrange,
          },
        ]}
      >
        <View style={{ flex: 1 }}>
          <Text style={styles.storeLabel} numberOfLines={1}>
            {portal?.store?.name || 'Tulsi Mart'} • Staff Workspace
          </Text>
          <Text style={styles.greetingText} numberOfLines={1}>
            Hi, {emp?.name || 'Employee'}
          </Text>
          {emp && (
            <View style={styles.roleBadgeRow}>
              <View style={styles.rolePill}>
                <Text style={styles.rolePillText}>{emp.role}</Text>
              </View>
              <Text style={styles.codeText}>{emp.employee_code}</Text>
            </View>
          )}
        </View>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          <TouchableOpacity style={styles.headerIconBtn} onPress={toggleTheme}>
            <AppIcon name={isDark ? 'sun' : 'moon'} size={18} color="#FFFFFF" />
          </TouchableOpacity>
          <TouchableOpacity style={styles.headerIconBtn} onPress={handleLogout}>
            <AppIcon name="logout" size={18} color="#FFFFFF" />
          </TouchableOpacity>
        </View>
      </View>

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={brandColors.primaryOrange} />
          <Text style={{ marginTop: 8, color: colors.textSecondary }}>Loading your workspace...</Text>
        </View>
      ) : (
        <ScrollView
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              colors={[brandColors.primaryOrange]}
            />
          }
          contentContainerStyle={{ padding: 14, paddingBottom: 32 + insets.bottom }}
        >
          {/* Permitted Work Modules */}
          <Text style={[styles.sectionHeader, { color: colors.textPrimary }]}>Assigned Store Work</Text>
          {permittedShortcuts.length === 0 ? (
            <View style={[styles.card, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
              <Text style={{ fontSize: 13.5, color: colors.textSecondary }}>
                No store modules are currently enabled for your role. Please contact your store owner.
              </Text>
            </View>
          ) : (
            <View style={styles.shortcutGrid}>
              {permittedShortcuts.map((sc) => (
                <TouchableOpacity
                  key={sc.id}
                  activeOpacity={0.8}
                  onPress={() => navigation.navigate(sc.route)}
                  style={[styles.shortcutCard, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}
                >
                  <View style={[styles.shortcutIcon, { backgroundColor: sc.bg }]}>
                    <AppIcon name={sc.icon} size={20} color={sc.color} />
                  </View>
                  <Text style={[styles.shortcutTitle, { color: colors.textPrimary }]} numberOfLines={1}>
                    {sc.title}
                  </Text>
                  <Text style={{ fontSize: 11.5, color: colors.textSecondary }} numberOfLines={1}>
                    {sc.subtitle}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
          )}

          {/* Salary Summary & History */}
          <Text style={[styles.sectionHeader, { color: colors.textPrimary, marginTop: 6 }]}>
            Salary Details
          </Text>
          <View style={[styles.card, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
            <View style={styles.salTopRow}>
              <View>
                <Text style={{ fontSize: 12, color: colors.textSecondary }}>Monthly Salary</Text>
                <Text style={{ fontSize: 20, fontWeight: '900', color: brandColors.primaryOrange }}>
                  {formatCurrency(portal?.salary_summary?.monthly_salary ?? 0)}
                </Text>
              </View>
              <View style={{ alignItems: 'flex-end' }}>
                <Text style={{ fontSize: 12, color: colors.textSecondary }}>Total Paid Received</Text>
                <Text style={{ fontSize: 16, fontWeight: '800', color: '#2EAD64' }}>
                  {formatCurrency(portal?.salary_summary?.total_paid_received ?? 0)}
                </Text>
              </View>
            </View>

            {(portal?.recent_salaries || []).length === 0 ? (
              <Text style={{ fontSize: 12.5, color: colors.textSecondary, marginTop: 10 }}>
                No monthly salary payouts recorded yet.
              </Text>
            ) : (
              (portal?.recent_salaries || []).map((sal) => (
                <View key={sal.id} style={[styles.listRow, { borderTopColor: colors.borderLight }]}>
                  <View>
                    <Text style={{ fontSize: 13.5, fontWeight: '800', color: colors.textPrimary }}>
                      {sal.salary_month} • {formatCurrency(sal.net_salary)}
                    </Text>
                    <Text style={{ fontSize: 11.5, color: colors.textSecondary }}>
                      {sal.payment_date
                        ? `Paid on ${sal.payment_date} (${sal.payment_method || 'CASH'})`
                        : 'Pending payment'}
                    </Text>
                  </View>
                  <View
                    style={[
                      styles.badge,
                      {
                        backgroundColor:
                          sal.status === 'paid'
                            ? isDark
                              ? '#143624'
                              : '#EAF8F0'
                            : isDark
                            ? '#3B191B'
                            : '#FFEBEE',
                      },
                    ]}
                  >
                    <Text
                      style={{
                        fontSize: 11,
                        fontWeight: '800',
                        color: sal.status === 'paid' ? '#2EAD64' : '#E53935',
                      }}
                    >
                      {sal.status.toUpperCase()}
                    </Text>
                  </View>
                </View>
              ))
            )}
          </View>

          {/* Leave Management */}
          <View style={styles.sectionHeaderRow}>
            <Text style={[styles.sectionHeader, { color: colors.textPrimary, marginBottom: 0 }]}>
              Leave Management
            </Text>
            <TouchableOpacity
              style={[styles.reqLeaveBtn, { backgroundColor: brandColors.primaryOrange }]}
              onPress={() => setShowLeaveModal(true)}
            >
              <AppIcon name="plus" size={14} color="#FFFFFF" />
              <Text style={{ color: '#FFFFFF', fontSize: 12, fontWeight: '800' }}>Request Leave</Text>
            </TouchableOpacity>
          </View>

          <View style={[styles.card, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
            <View style={styles.leaveCountsRow}>
              <Text style={{ fontSize: 12.5, fontWeight: '700', color: '#F57C00' }}>
                Pending: {portal?.leave_summary?.pending ?? 0}
              </Text>
              <Text style={{ fontSize: 12.5, fontWeight: '700', color: '#2EAD64' }}>
                Approved: {portal?.leave_summary?.approved ?? 0}
              </Text>
              <Text style={{ fontSize: 12.5, fontWeight: '700', color: '#E53935' }}>
                Rejected: {portal?.leave_summary?.rejected ?? 0}
              </Text>
            </View>

            {(portal?.recent_leaves || []).length === 0 ? (
              <Text style={{ fontSize: 12.5, color: colors.textSecondary, marginTop: 10 }}>
                No leave requests yet. Tap "Request Leave" to apply.
              </Text>
            ) : (
              (portal?.recent_leaves || []).map((lv) => (
                <View key={lv.id} style={[styles.listRow, { borderTopColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={{ fontSize: 13.5, fontWeight: '800', color: colors.textPrimary }}>
                      {lv.leave_type.toUpperCase()} • {lv.start_date} → {lv.end_date} ({lv.days_count}d)
                    </Text>
                    <Text style={{ fontSize: 12, color: colors.textSecondary, marginTop: 2 }}>
                      {lv.reason}
                    </Text>
                    {lv.owner_remark ? (
                      <Text style={{ fontSize: 11.5, color: brandColors.primaryOrange, marginTop: 3 }}>
                        Owner: {lv.owner_remark}
                      </Text>
                    ) : null}
                  </View>
                  <View
                    style={[
                      styles.badge,
                      {
                        backgroundColor:
                          lv.status === 'approved'
                            ? '#EAF8F0'
                            : lv.status === 'rejected'
                            ? '#FFEBEE'
                            : '#FFF3E0',
                      },
                    ]}
                  >
                    <Text
                      style={{
                        fontSize: 11,
                        fontWeight: '800',
                        color:
                          lv.status === 'approved'
                            ? '#2EAD64'
                            : lv.status === 'rejected'
                            ? '#E53935'
                            : '#F57C00',
                      }}
                    >
                      {lv.status.toUpperCase()}
                    </Text>
                  </View>
                </View>
              ))
            )}
          </View>

          {/* My Profile Card */}
          {emp && (
            <>
              <Text style={[styles.sectionHeader, { color: colors.textPrimary }]}>My Profile</Text>
              <View style={[styles.card, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder, gap: 6 }]}>
                <Text style={{ fontSize: 13.5, fontWeight: '700', color: colors.textPrimary }}>
                  Name: {emp.name} ({emp.employee_code})
                </Text>
                <Text style={{ fontSize: 13, color: colors.textSecondary }}>Job Role: {emp.role}</Text>
                <Text style={{ fontSize: 13, color: colors.textSecondary }}>Phone: {emp.phone}</Text>
                {emp.email ? (
                  <Text style={{ fontSize: 13, color: colors.textSecondary }}>Email: {emp.email}</Text>
                ) : null}
                {emp.joining_date ? (
                  <Text style={{ fontSize: 13, color: colors.textSecondary }}>
                    Joining Date: {emp.joining_date}
                  </Text>
                ) : null}
                {emp.address ? (
                  <Text style={{ fontSize: 13, color: colors.textSecondary }}>Address: {emp.address}</Text>
                ) : null}
              </View>
            </>
          )}
        </ScrollView>
      )}

      {/* Request Leave Modal */}
      <Modal
        visible={showLeaveModal}
        transparent
        animationType="slide"
        onRequestClose={() => setShowLeaveModal(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <View style={styles.modalHeader}>
              <Text style={{ fontSize: 17, fontWeight: '900', color: colors.textPrimary }}>Request Leave</Text>
              <TouchableOpacity onPress={() => setShowLeaveModal(false)}>
                <AppIcon name="close" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>
            <ScrollView showsVerticalScrollIndicator={false}>
              <Text style={{ fontSize: 13, fontWeight: '700', color: colors.textPrimary, marginBottom: 8 }}>
                Leave Type
              </Text>
              <View style={styles.typeRow}>
                {LEAVE_TYPES.map((lt) => {
                  const active = leaveType === lt;
                  return (
                    <TouchableOpacity
                      key={lt}
                      onPress={() => setLeaveType(lt)}
                      style={[
                        styles.chip,
                        {
                          backgroundColor: active ? brandColors.primaryOrange : colors.background,
                          borderColor: active ? brandColors.primaryOrange : colors.border,
                        },
                      ]}
                    >
                      <Text style={{ fontSize: 12, fontWeight: '700', color: active ? '#FFFFFF' : colors.textSecondary }}>
                        {lt.toUpperCase()}
                      </Text>
                    </TouchableOpacity>
                  );
                })}
              </View>
              <CalendarDatePicker
                label="Start Date"
                required
                value={startDate}
                onChange={setStartDate}
              />
              <CalendarDatePicker
                label="End Date"
                required
                minDate={startDate}
                value={endDate}
                onChange={setEndDate}
              />
              <AppInput
                label="Reason"
                required
                placeholder="Reason for leave request"
                value={reason}
                onChangeText={setReason}
              />
              <AppButton title="Submit Leave Request" onPress={handleSubmitLeave} loading={submittingLeave} />
            </ScrollView>
          </View>
        </View>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  root: { flex: 1 },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingBottom: 16,
    borderBottomLeftRadius: 22,
    borderBottomRightRadius: 22,
    gap: 12,
  },
  storeLabel: { fontSize: 12, fontWeight: '700', color: 'rgba(255,255,255,0.88)' },
  greetingText: { fontSize: 21, fontWeight: '900', color: '#FFFFFF', marginTop: 2 },
  roleBadgeRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 6 },
  rolePill: {
    backgroundColor: 'rgba(255,255,255,0.22)',
    paddingHorizontal: 10,
    paddingVertical: 3,
    borderRadius: 8,
  },
  rolePillText: { color: '#FFFFFF', fontSize: 11.5, fontWeight: '800' },
  codeText: { color: 'rgba(255,255,255,0.9)', fontSize: 12, fontWeight: '700' },
  headerIconBtn: {
    width: 38,
    height: 38,
    borderRadius: 12,
    backgroundColor: 'rgba(255,255,255,0.2)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  sectionHeader: { fontSize: 15.5, fontWeight: '900', marginBottom: 10 },
  sectionHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 10,
  },
  shortcutGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
    marginBottom: 14,
  },
  shortcutCard: {
    width: '48%',
    borderRadius: 16,
    borderWidth: 1,
    padding: 13,
  },
  shortcutIcon: {
    width: 40,
    height: 40,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 8,
  },
  shortcutTitle: { fontSize: 14, fontWeight: '800', marginBottom: 2 },
  card: {
    borderRadius: 16,
    borderWidth: 1,
    padding: 14,
    marginBottom: 14,
  },
  salTopRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  listRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 10,
    marginTop: 10,
    borderTopWidth: 1,
    gap: 10,
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 7,
  },
  reqLeaveBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 10,
  },
  leaveCountsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'center',
    padding: 16,
  },
  modalCard: { borderRadius: 20, padding: 18, maxHeight: '85%' },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  typeRow: { flexDirection: 'row', gap: 8, flexWrap: 'wrap', marginBottom: 12 },
  chip: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 18, borderWidth: 1 },
});

export default EmployeeDashboardScreen;
