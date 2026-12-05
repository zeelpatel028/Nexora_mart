import React, { useState, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  ScrollView,
  TouchableOpacity,
  TextInput,
  Modal,
  Alert,
  RefreshControl,
  ActivityIndicator,
  Switch,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { RootStackParamList } from '../../navigation/types';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';
import { useFocusEffect } from '../../stores/grocery/grocery_components/hooks/useFocusEffect';
import { useToast } from '../common/ToastProvider';
import { useAuth } from '../../navigation/context/AuthContext';
import employeeService from '../../services/employeeService';
import {
  Employee,
  EmployeeCredentialsResponse,
  EmployeeLeave,
  EmployeeSalary,
  EmployeeSummary,
} from '../../api/types';
import AppHeader from '../../stores/grocery/grocery_components/components/layout/AppHeader';
import AppButton from '../../stores/grocery/grocery_components/components/common/AppButton';
import AppInput from '../../stores/grocery/grocery_components/components/common/AppInput';
import AppCard from '../../stores/grocery/grocery_components/components/common/AppCard';
import AppIcon from '../../stores/grocery/grocery_components/components/icons/AppIcon';
import EmptyState from '../../stores/grocery/grocery_components/components/common/EmptyState';
import CalendarDatePicker from '../common/CalendarDatePicker';
import { formatCurrency } from '../../stores/grocery/grocery_components/utils/formatters';
import { countGrantedModules } from './permissionConfig';

type NavProp = NativeStackNavigationProp<RootStackParamList>;

const ROLE_OPTIONS = ['Cashier', 'Manager', 'Staff', 'Accountant', 'Helper'];
const PAYMENT_METHODS = ['CASH', 'UPI', 'BANK_TRANSFER', 'CHEQUE'];

function getCurrentMonthStr(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
}

function shiftMonth(monthStr: string, delta: number): string {
  const [y, m] = monthStr.split('-').map(Number);
  const dt = new Date(y, (m || 1) - 1 + delta, 1);
  return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}`;
}

export const EmployeeManagementScreen: React.FC = () => {
  const navigation = useNavigation<NavProp>();
  const insets = useSafeAreaInsets();
  const { colors, brandColors, isDark } = useTheme();
  const { showToast } = useToast();
  const { isOwner } = useAuth();

  const [activeTab, setActiveTab] = useState<'staff' | 'salary' | 'leaves'>('staff');

  // Staff tab state
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [summary, setSummary] = useState<EmployeeSummary>({
    total_count: 0,
    active_count: 0,
    inactive_count: 0,
    monthly_payroll: 0,
    pending_leaves: 0,
    unpaid_salaries_month: 0,
    current_month: getCurrentMonthStr(),
  });
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>('all');
  const [roleFilter, setRoleFilter] = useState<string>('All');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // Add / Edit Modal
  const [showEmpModal, setShowEmpModal] = useState(false);
  const [editingEmp, setEditingEmp] = useState<Employee | null>(null);
  const [formName, setFormName] = useState('');
  const [formPhone, setFormPhone] = useState('');
  const [formEmail, setFormEmail] = useState('');
  const [formAddress, setFormAddress] = useState('');
  const [formRole, setFormRole] = useState('Cashier');
  const [formSalary, setFormSalary] = useState('');
  const [formJoinDate, setFormJoinDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [formNotes, setFormNotes] = useState('');
  const [formGenCreds, setFormGenCreds] = useState(false);
  const [submittingEmp, setSubmittingEmp] = useState(false);

  // Credentials Modal
  const [credModalEmp, setCredModalEmp] = useState<Employee | null>(null);
  const [credEmail, setCredEmail] = useState('');
  const [generatedCreds, setGeneratedCreds] = useState<EmployeeCredentialsResponse | null>(null);
  const [generatingCreds, setGeneratingCreds] = useState(false);

  // Salary Tab State
  const [salaryMonth, setSalaryMonth] = useState(getCurrentMonthStr);
  const [salaryStatusFilter, setSalaryStatusFilter] = useState<'all' | 'paid' | 'unpaid'>('all');
  const [salaries, setSalaries] = useState<EmployeeSalary[]>([]);
  const [salarySummary, setSalarySummary] = useState({
    total_amount: 0,
    paid_total: 0,
    unpaid_total: 0,
    paid_count: 0,
    unpaid_count: 0,
  });
  const [salaryLoading, setSalaryLoading] = useState(false);

  // Record / Pay Salary Modal
  const [showSalaryModal, setShowSalaryModal] = useState(false);
  const [salTargetEmp, setSalTargetEmp] = useState<Employee | null>(null);
  const [salMonthInput, setSalMonthInput] = useState(getCurrentMonthStr());
  const [salBase, setSalBase] = useState('');
  const [salBonus, setSalBonus] = useState('0');
  const [salDeductions, setSalDeductions] = useState('0');
  const [salStatus, setSalStatus] = useState<'paid' | 'unpaid'>('paid');
  const [salPayDate, setSalPayDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [salMethod, setSalMethod] = useState('CASH');
  const [salNotes, setSalNotes] = useState('');
  const [savingSalary, setSavingSalary] = useState(false);

  // Leaves Tab State
  const [leaveFilter, setLeaveFilter] = useState<'all' | 'pending' | 'approved' | 'rejected'>('pending');
  const [leaves, setLeaves] = useState<EmployeeLeave[]>([]);
  const [leaveCounts, setLeaveCounts] = useState({ pending: 0, approved: 0, rejected: 0 });
  const [leavesLoading, setLeavesLoading] = useState(false);
  const [reviewingLeave, setReviewingLeave] = useState<EmployeeLeave | null>(null);
  const [reviewAction, setReviewAction] = useState<'approved' | 'rejected'>('approved');
  const [reviewRemark, setReviewRemark] = useState('');
  const [submittingReview, setSubmittingReview] = useState(false);

  const loadEmployees = useCallback(async () => {
    try {
      const res = await employeeService.listEmployees({
        search: search.trim() || undefined,
        status: statusFilter,
        role: roleFilter !== 'All' ? roleFilter : undefined,
        page: 1,
        limit: 100,
      });
      setEmployees(res.items || []);
      if (res.summary) setSummary(res.summary);
    } catch (err: any) {
      showToast(err?.message || 'Failed to load employees', 'error');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [search, statusFilter, roleFilter, showToast]);

  const loadSalaries = useCallback(async () => {
    setSalaryLoading(true);
    try {
      const res = await employeeService.listAllSalaries({
        month: salaryMonth,
        status: salaryStatusFilter,
        page: 1,
        limit: 100,
      });
      setSalaries(res.items || []);
      if (res.summary) setSalarySummary(res.summary);
    } catch (err: any) {
      showToast(err?.message || 'Failed to load salary records', 'error');
    } finally {
      setSalaryLoading(false);
      setRefreshing(false);
    }
  }, [salaryMonth, salaryStatusFilter, showToast]);

  const loadLeaves = useCallback(async () => {
    setLeavesLoading(true);
    try {
      const res = await employeeService.listAllLeaves({
        status: leaveFilter,
        page: 1,
        limit: 100,
      });
      setLeaves(res.items || []);
      if (res.summary) setLeaveCounts(res.summary);
    } catch (err: any) {
      showToast(err?.message || 'Failed to load leave requests', 'error');
    } finally {
      setLeavesLoading(false);
      setRefreshing(false);
    }
  }, [leaveFilter, showToast]);

  useFocusEffect(
    useCallback(() => {
      if (!isOwner) return;
      if (activeTab === 'staff') loadEmployees();
      else if (activeTab === 'salary') loadSalaries();
      else loadLeaves();
    }, [isOwner, activeTab, loadEmployees, loadSalaries, loadLeaves])
  );

  const onRefresh = () => {
    setRefreshing(true);
    if (activeTab === 'staff') loadEmployees();
    else if (activeTab === 'salary') loadSalaries();
    else loadLeaves();
  };

  // --- Staff Actions ---
  const openAddModal = () => {
    setEditingEmp(null);
    setFormName('');
    setFormPhone('');
    setFormEmail('');
    setFormAddress('');
    setFormRole('Cashier');
    setFormSalary('');
    setFormJoinDate(new Date().toISOString().slice(0, 10));
    setFormNotes('');
    setFormGenCreds(false);
    setShowEmpModal(true);
  };

  const openEditModal = (emp: Employee) => {
    setEditingEmp(emp);
    setFormName(emp.name || '');
    setFormPhone(emp.phone || '');
    setFormEmail(emp.email || '');
    setFormAddress(emp.address || '');
    setFormRole(emp.role || 'Staff');
    setFormSalary(emp.salary ? String(emp.salary) : '');
    setFormJoinDate(emp.joining_date || new Date().toISOString().slice(0, 10));
    setFormNotes(emp.notes || '');
    setFormGenCreds(false);
    setShowEmpModal(true);
  };

  const handleSaveEmployee = async () => {
    if (!formName.trim()) {
      showToast('Employee name is required', 'error');
      return;
    }
    if (!formPhone.trim() || formPhone.trim().length < 5) {
      showToast('Valid phone number is required', 'error');
      return;
    }
    if (formGenCreds && !formEmail.trim()) {
      showToast('Email is required to generate login credentials', 'error');
      return;
    }
    const parsedSalary = Number(formSalary || 0);
    if (Number.isNaN(parsedSalary) || parsedSalary < 0) {
      showToast('Please enter a valid salary amount', 'error');
      return;
    }

    setSubmittingEmp(true);
    try {
      if (editingEmp) {
        await employeeService.updateEmployee(editingEmp.id, {
          name: formName.trim(),
          phone: formPhone.trim(),
          email: formEmail.trim() || undefined,
          address: formAddress.trim() || undefined,
          role: formRole.trim() || 'Staff',
          salary: parsedSalary,
          joining_date: formJoinDate.trim() || undefined,
          notes: formNotes.trim() || undefined,
        });
        showToast(`${formName.trim()} updated successfully`);
        setShowEmpModal(false);
      } else {
        const created = await employeeService.createEmployee({
          name: formName.trim(),
          phone: formPhone.trim(),
          email: formEmail.trim() || undefined,
          address: formAddress.trim() || undefined,
          role: formRole.trim() || 'Staff',
          salary: parsedSalary,
          joining_date: formJoinDate.trim() || undefined,
          notes: formNotes.trim() || undefined,
          generate_credentials: formGenCreds,
        });
        showToast(`${formName.trim()} added successfully`);
        setShowEmpModal(false);
        if (created.credentials) {
          setCredModalEmp(created);
          setCredEmail(created.credentials.login_email);
          setGeneratedCreds(created.credentials);
        }
      }
      await loadEmployees();
    } catch (err: any) {
      showToast(err?.message || 'Failed to save employee', 'error');
    } finally {
      setSubmittingEmp(false);
    }
  };

  const handleToggleActive = async (emp: Employee) => {
    const nextState = !emp.is_active;
    try {
      await employeeService.toggleStatus(emp.id, nextState);
      showToast(
        nextState ? `${emp.name} activated` : `${emp.name} deactivated`,
        nextState ? 'success' : 'info'
      );
      await loadEmployees();
    } catch (err: any) {
      showToast(err?.message || 'Failed to update status', 'error');
    }
  };

  const handleDeleteEmployee = (emp: Employee) => {
    Alert.alert(
      'Delete Employee',
      `Remove "${emp.name}" from store staff? Their login access will be revoked immediately.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: async () => {
            try {
              await employeeService.deleteEmployee(emp.id);
              showToast(`${emp.name} removed`);
              await loadEmployees();
            } catch (err: any) {
              showToast(err?.message || 'Failed to delete employee', 'error');
            }
          },
        },
      ]
    );
  };

  const openCredModal = (emp: Employee) => {
    setCredModalEmp(emp);
    setCredEmail(emp.login_email || emp.email || '');
    setGeneratedCreds(null);
  };

  const handleGenerateCredentials = async () => {
    if (!credModalEmp) return;
    if (!credEmail.trim()) {
      showToast('Login email is required', 'error');
      return;
    }
    setGeneratingCreds(true);
    try {
      const creds = await employeeService.generateCredentials(credModalEmp.id, {
        email: credEmail.trim().toLowerCase(),
      });
      setGeneratedCreds(creds);
      showToast('Login credentials generated securely');
      await loadEmployees();
    } catch (err: any) {
      showToast(err?.message || 'Failed to generate credentials', 'error');
    } finally {
      setGeneratingCreds(false);
    }
  };

  // --- Salary Actions ---
  const openRecordSalaryModal = (emp: Employee, existing?: EmployeeSalary) => {
    setSalTargetEmp(emp);
    setSalMonthInput(existing?.salary_month || salaryMonth || getCurrentMonthStr());
    setSalBase(String(existing?.base_salary ?? emp.salary ?? 0));
    setSalBonus(String(existing?.bonus ?? 0));
    setSalDeductions(String(existing?.deductions ?? 0));
    setSalStatus((existing?.status === 'unpaid' ? 'unpaid' : 'paid') as 'paid' | 'unpaid');
    setSalPayDate(existing?.payment_date || new Date().toISOString().slice(0, 10));
    setSalMethod(existing?.payment_method || 'CASH');
    setSalNotes(existing?.notes || '');
    setShowSalaryModal(true);
  };

  const computedNetSalary = useMemo(() => {
    const b = Number(salBase || 0);
    const bo = Number(salBonus || 0);
    const d = Number(salDeductions || 0);
    return Math.max(0, (Number.isNaN(b) ? 0 : b) + (Number.isNaN(bo) ? 0 : bo) - (Number.isNaN(d) ? 0 : d));
  }, [salBase, salBonus, salDeductions]);

  const handleSaveSalary = async () => {
    if (!salTargetEmp) return;
    if (!/^\d{4}-\d{2}$/.test(salMonthInput.trim())) {
      showToast('Salary month must be in YYYY-MM format', 'error');
      return;
    }
    setSavingSalary(true);
    try {
      await employeeService.recordSalary(salTargetEmp.id, {
        salary_month: salMonthInput.trim(),
        base_salary: Number(salBase || 0),
        bonus: Number(salBonus || 0),
        deductions: Number(salDeductions || 0),
        status: salStatus,
        payment_date: salStatus === 'paid' ? salPayDate.trim() || undefined : undefined,
        payment_method: salStatus === 'paid' ? salMethod : undefined,
        notes: salNotes.trim() || undefined,
      });
      showToast(`Salary for ${salTargetEmp.name} saved`);
      setShowSalaryModal(false);
      if (activeTab === 'salary') await loadSalaries();
      else await loadEmployees();
    } catch (err: any) {
      showToast(err?.message || 'Failed to save salary', 'error');
    } finally {
      setSavingSalary(false);
    }
  };

  const handleQuickToggleSalaryStatus = async (sal: EmployeeSalary) => {
    const nextStatus = sal.status === 'paid' ? 'unpaid' : 'paid';
    try {
      await employeeService.paySalary(sal.id, {
        status: nextStatus,
        payment_date: nextStatus === 'paid' ? new Date().toISOString().slice(0, 10) : undefined,
        payment_method: nextStatus === 'paid' ? sal.payment_method || 'CASH' : undefined,
      });
      showToast(`Marked ${sal.employee_name || 'salary'} as ${nextStatus}`);
      await loadSalaries();
    } catch (err: any) {
      showToast(err?.message || 'Failed to update salary status', 'error');
    }
  };

  const unrecordedEmployeesForMonth = useMemo(() => {
    const recordedIds = new Set(salaries.map((s) => s.employee_id));
    return employees.filter((e) => e.is_active && !recordedIds.has(e.id));
  }, [employees, salaries]);

  // --- Leave Actions ---
  const openReviewModal = (lv: EmployeeLeave, action: 'approved' | 'rejected') => {
    setReviewingLeave(lv);
    setReviewAction(action);
    setReviewRemark('');
  };

  const handleConfirmLeaveReview = async () => {
    if (!reviewingLeave) return;
    setSubmittingReview(true);
    try {
      await employeeService.reviewLeave(reviewingLeave.id, {
        status: reviewAction,
        owner_remark: reviewRemark.trim() || undefined,
      });
      showToast(`Leave request ${reviewAction}`);
      setReviewingLeave(null);
      await loadLeaves();
      loadEmployees();
    } catch (err: any) {
      showToast(err?.message || 'Failed to update leave request', 'error');
    } finally {
      setSubmittingReview(false);
    }
  };

  if (!isOwner) {
    return (
      <View style={[styles.root, { backgroundColor: colors.background }]}>
        <AppHeader title="Employees" showBack />
        <EmptyState
          title="Owner Access Required"
          description="Only the store owner can manage employees, salaries, and permissions."
        />
      </View>
    );
  }

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <AppHeader
        title="Employee Management"
        subtitle={`${summary.active_count} active • ${formatCurrency(summary.monthly_payroll)}/mo`}
        showBack
        rightAction={
          <TouchableOpacity
            onPress={openAddModal}
            style={[styles.headerAddBtn, { backgroundColor: brandColors.primaryOrange }]}
            activeOpacity={0.85}
          >
            <AppIcon name="plus" size={16} color="#FFFFFF" />
            <Text style={styles.headerAddText}>Add</Text>
          </TouchableOpacity>
        }
      />

      {/* Segmented Top Tabs */}
      <View style={[styles.tabBar, { backgroundColor: colors.surface, borderBottomColor: colors.borderLight }]}>
        {[
          { key: 'staff', label: `Staff (${summary.total_count})` },
          { key: 'salary', label: 'Monthly Salary' },
          {
            key: 'leaves',
            label: summary.pending_leaves > 0 ? `Leaves (${summary.pending_leaves})` : 'Leaves',
          },
        ].map((t) => {
          const active = activeTab === t.key;
          return (
            <TouchableOpacity
              key={t.key}
              onPress={() => setActiveTab(t.key as any)}
              style={[
                styles.tabItem,
                active && { borderBottomColor: brandColors.primaryOrange, borderBottomWidth: 2.5 },
              ]}
            >
              <Text
                style={[
                  styles.tabLabel,
                  { color: active ? brandColors.primaryOrange : colors.textSecondary },
                ]}
              >
                {t.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </View>

      {/* TAB 1: STAFF DIRECTORY */}
      {activeTab === 'staff' && (
        <FlatList
          data={employees}
          keyExtractor={(item) => String(item.id)}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              colors={[brandColors.primaryOrange]}
            />
          }
          contentContainerStyle={{ padding: 14, paddingBottom: 32 + insets.bottom }}
          ListHeaderComponent={
            <View>
              {/* Customer-Style 3-Column Admin Summary Bar */}
              <View
                style={[
                  styles.summaryBar,
                  { backgroundColor: colors.cardBg, borderColor: colors.cardBorder },
                ]}
              >
                <View style={styles.summaryBox}>
                  <Text style={[styles.summaryLabel, { color: colors.textMuted }]}>Active Staff</Text>
                  <Text style={[styles.summaryVal, { color: brandColors.primaryOrange }]}>
                    {summary.active_count}
                    <Text style={{ fontSize: 12, color: colors.textMuted }}>/{summary.total_count}</Text>
                  </Text>
                  <Text style={[styles.summarySub, { color: colors.textMuted }]}>Staff Members</Text>
                </View>
                <View
                  style={[
                    styles.summaryBox,
                    styles.summaryBoxMiddle,
                    { borderColor: colors.borderLight },
                  ]}
                >
                  <Text style={[styles.summaryLabel, { color: colors.textMuted }]}>Monthly Payroll</Text>
                  <Text style={[styles.summaryVal, { color: '#2EAD64' }]} numberOfLines={1}>
                    {formatCurrency(summary.monthly_payroll)}
                  </Text>
                  <Text style={[styles.summarySub, { color: colors.textMuted }]}>Salary Budget</Text>
                </View>
                <View style={styles.summaryBox}>
                  <Text style={[styles.summaryLabel, { color: colors.textMuted }]}>Pending Leaves</Text>
                  <Text
                    style={[
                      styles.summaryVal,
                      { color: summary.pending_leaves > 0 ? '#E53935' : colors.textPrimary },
                    ]}
                  >
                    {summary.pending_leaves}
                  </Text>
                  <Text style={[styles.summarySub, { color: colors.textMuted }]}>Requests</Text>
                </View>
              </View>

              {/* Search Bar */}
              <View
                style={[
                  styles.searchBox,
                  { backgroundColor: colors.surface, borderColor: colors.border },
                ]}
              >
                <AppIcon name="search" size={18} color={colors.textMuted} />
                <TextInput
                  style={[styles.searchInput, { color: colors.textPrimary }]}
                  placeholder="Search name, phone, code, or role..."
                  placeholderTextColor={colors.textPlaceholder}
                  value={search}
                  onChangeText={setSearch}
                />
                {search ? (
                  <TouchableOpacity onPress={() => setSearch('')}>
                    <AppIcon name="close" size={16} color={colors.textMuted} />
                  </TouchableOpacity>
                ) : null}
              </View>

              {/* Filters */}
              <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginBottom: 12 }}>
                <View style={styles.filterRow}>
                  {(['all', 'active', 'inactive'] as const).map((st) => {
                    const active = statusFilter === st;
                    return (
                      <TouchableOpacity
                        key={st}
                        onPress={() => setStatusFilter(st)}
                        style={[
                          styles.chip,
                          {
                            backgroundColor: active ? brandColors.primaryOrange : colors.surface,
                            borderColor: active ? brandColors.primaryOrange : colors.border,
                          },
                        ]}
                      >
                        <Text
                          style={[
                            styles.chipText,
                            { color: active ? '#FFFFFF' : colors.textSecondary },
                          ]}
                        >
                          {st === 'all' ? 'All Status' : st === 'active' ? 'Active' : 'Inactive'}
                        </Text>
                      </TouchableOpacity>
                    );
                  })}
                  {['All', ...ROLE_OPTIONS].map((r) => {
                    const active = roleFilter === r;
                    return (
                      <TouchableOpacity
                        key={r}
                        onPress={() => setRoleFilter(r)}
                        style={[
                          styles.chip,
                          {
                            backgroundColor: active ? (isDark ? '#3D240E' : '#FFF3E0') : colors.surface,
                            borderColor: active ? brandColors.primaryOrange : colors.border,
                          },
                        ]}
                      >
                        <Text
                          style={[
                            styles.chipText,
                            { color: active ? brandColors.primaryOrange : colors.textSecondary },
                          ]}
                        >
                          {r === 'All' ? 'All Roles' : r}
                        </Text>
                      </TouchableOpacity>
                    );
                  })}
                </View>
              </ScrollView>
            </View>
          }
          ListEmptyComponent={
            loading ? (
              <View style={styles.centerLoader}>
                <ActivityIndicator size="large" color={brandColors.primaryOrange} />
                <Text style={[styles.loaderText, { color: colors.textSecondary }]}>Loading staff...</Text>
              </View>
            ) : (
              <EmptyState
                title="No Employees Found"
                description="Add your first employee to manage salaries, permissions, leaves, and staff login access."
                actionTitle="+ Add Employee"
                onAction={openAddModal}
              />
            )
          }
          renderItem={({ item }) => {
            const initials = (item.name || 'E')
              .split(' ')
              .slice(0, 2)
              .map((s) => s[0]?.toUpperCase() || '')
              .join('');
            const permCount = countGrantedModules(item.permissions);

            return (
              <AppCard
                style={[
                  styles.empCard,
                  {
                    backgroundColor: colors.cardBg,
                    borderColor: colors.cardBorder,
                    opacity: item.is_active ? 1 : 0.78,
                  },
                ]}
              >
                <TouchableOpacity
                  activeOpacity={0.8}
                  onPress={() => navigation.navigate('EmployeeDetail', { employeeId: item.id })}
                  style={styles.empTopRow}
                >
                  <View
                    style={[
                      styles.avatar,
                      {
                        backgroundColor: item.is_active
                          ? isDark
                            ? '#3D240E'
                            : '#FFF3E0'
                          : colors.surfaceSubtle,
                        borderColor: item.is_active
                          ? isDark
                            ? brandColors.darkOrange
                            : '#FFE0B2'
                          : colors.borderLight,
                      },
                    ]}
                  >
                    <Text
                      style={[
                        styles.avatarText,
                        { color: item.is_active ? brandColors.primaryOrange : colors.textMuted },
                      ]}
                    >
                      {initials}
                    </Text>
                  </View>

                  <View style={{ flex: 1 }}>
                    <View style={styles.nameRow}>
                      <Text style={[styles.empName, { color: colors.textPrimary }]} numberOfLines={1}>
                        {item.name}
                      </Text>
                      <View
                        style={[
                          styles.statusPill,
                          {
                            backgroundColor: item.is_active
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
                          style={[
                            styles.statusPillText,
                            { color: item.is_active ? '#2EAD64' : '#E53935' },
                          ]}
                        >
                          {item.is_active ? 'Active' : 'Inactive'}
                        </Text>
                      </View>
                    </View>

                    <Text style={[styles.empMeta, { color: colors.textSecondary }]}>
                      {item.role} • {item.employee_code} • {item.phone}
                    </Text>

                    <View style={styles.badgeStrip}>
                      <View style={[styles.miniBadge, { backgroundColor: isDark ? '#232C3D' : '#F1F5F9' }]}>
                        <Text style={[styles.miniBadgeText, { color: colors.textPrimary }]}>
                          {formatCurrency(item.salary)}/mo
                        </Text>
                      </View>
                      <View
                        style={[
                          styles.miniBadge,
                          {
                            backgroundColor:
                              item.current_month_salary_status === 'paid'
                                ? isDark
                                  ? '#143624'
                                  : '#EAF8F0'
                                : isDark
                                ? '#3D240E'
                                : '#FFF3E0',
                          },
                        ]}
                      >
                        <Text
                          style={[
                            styles.miniBadgeText,
                            {
                              color:
                                item.current_month_salary_status === 'paid'
                                  ? '#2EAD64'
                                  : brandColors.primaryOrange,
                            },
                          ]}
                        >
                          {item.current_month_salary_status === 'paid' ? 'Salary Paid' : 'Salary Unpaid'}
                        </Text>
                      </View>
                      <View style={[styles.miniBadge, { backgroundColor: isDark ? '#172C45' : '#E3F2FD' }]}>
                        <Text style={[styles.miniBadgeText, { color: '#2196F3' }]}>
                          {permCount} Modules
                        </Text>
                      </View>
                      {item.has_login && (
                        <View style={[styles.miniBadge, { backgroundColor: isDark ? '#2B1F47' : '#F3EEFF' }]}>
                          <Text style={[styles.miniBadgeText, { color: '#8B5CF6' }]}>Login Active</Text>
                        </View>
                      )}
                    </View>
                  </View>
                </TouchableOpacity>

                {/* Quick Actions Bar */}
                <View style={[styles.cardActions, { borderTopColor: colors.borderLight }]}>
                  <TouchableOpacity
                    style={styles.actionBtn}
                    onPress={() => navigation.navigate('EmployeeDetail', { employeeId: item.id })}
                  >
                    <AppIcon name="shield" size={14} color={brandColors.primaryOrange} />
                    <Text style={[styles.actionBtnText, { color: brandColors.primaryOrange }]}>
                      Permissions
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.actionBtn} onPress={() => openCredModal(item)}>
                    <AppIcon name="lock" size={14} color="#8B5CF6" />
                    <Text style={[styles.actionBtnText, { color: '#8B5CF6' }]}>
                      {item.has_login ? 'Reset Login' : 'Credentials'}
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={styles.actionBtn}
                    onPress={() => openRecordSalaryModal(item)}
                  >
                    <AppIcon name="rupee" size={14} color="#2EAD64" />
                    <Text style={[styles.actionBtnText, { color: '#2EAD64' }]}>Salary</Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.actionBtn} onPress={() => openEditModal(item)}>
                    <AppIcon name="edit" size={14} color="#2196F3" />
                    <Text style={[styles.actionBtnText, { color: '#2196F3' }]}>Edit</Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.actionBtn} onPress={() => handleToggleActive(item)}>
                    <AppIcon
                      name={item.is_active ? 'close' : 'check'}
                      size={14}
                      color={item.is_active ? '#F57C00' : '#2EAD64'}
                    />
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.actionBtn} onPress={() => handleDeleteEmployee(item)}>
                    <AppIcon name="trash" size={14} color="#E53935" />
                  </TouchableOpacity>
                </View>
              </AppCard>
            );
          }}
        />
      )}

      {/* TAB 2: MONTHLY SALARY */}
      {activeTab === 'salary' && (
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
          {/* Month Selector */}
          <View style={[styles.monthBar, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
            <TouchableOpacity
              style={styles.monthArrow}
              onPress={() => setSalaryMonth((m) => shiftMonth(m, -1))}
            >
              <AppIcon name="back" size={18} color={colors.textPrimary} />
            </TouchableOpacity>
            <View style={{ alignItems: 'center' }}>
              <Text style={[styles.monthTitle, { color: colors.textPrimary }]}>{salaryMonth}</Text>
              <Text style={{ fontSize: 11, color: colors.textSecondary }}>Monthly Payroll Sheet</Text>
            </View>
            <TouchableOpacity
              style={styles.monthArrow}
              onPress={() => setSalaryMonth((m) => shiftMonth(m, 1))}
            >
              <AppIcon name="next" size={18} color={colors.textPrimary} />
            </TouchableOpacity>
          </View>

          {/* Summary Row */}
          <View style={styles.kpiRow}>
            <View style={[styles.kpiCard, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
              <Text style={[styles.kpiLabel, { color: colors.textSecondary }]}>Total</Text>
              <Text style={[styles.kpiVal, { color: colors.textPrimary }]}>
                {formatCurrency(salarySummary.total_amount)}
              </Text>
            </View>
            <View style={[styles.kpiCard, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
              <Text style={[styles.kpiLabel, { color: colors.textSecondary }]}>Paid ({salarySummary.paid_count})</Text>
              <Text style={[styles.kpiVal, { color: '#2EAD64' }]}>
                {formatCurrency(salarySummary.paid_total)}
              </Text>
            </View>
            <View style={[styles.kpiCard, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
              <Text style={[styles.kpiLabel, { color: colors.textSecondary }]}>Unpaid ({salarySummary.unpaid_count})</Text>
              <Text style={[styles.kpiVal, { color: '#E53935' }]}>
                {formatCurrency(salarySummary.unpaid_total)}
              </Text>
            </View>
          </View>

          {/* Filter Pills */}
          <View style={[styles.filterRow, { marginBottom: 12 }]}>
            {(['all', 'paid', 'unpaid'] as const).map((st) => {
              const active = salaryStatusFilter === st;
              return (
                <TouchableOpacity
                  key={st}
                  onPress={() => setSalaryStatusFilter(st)}
                  style={[
                    styles.chip,
                    {
                      backgroundColor: active ? brandColors.primaryOrange : colors.surface,
                      borderColor: active ? brandColors.primaryOrange : colors.border,
                    },
                  ]}
                >
                  <Text style={[styles.chipText, { color: active ? '#FFFFFF' : colors.textSecondary }]}>
                    {st.toUpperCase()}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>

          {salaryLoading ? (
            <View style={styles.centerLoader}>
              <ActivityIndicator size="large" color={brandColors.primaryOrange} />
            </View>
          ) : salaries.length === 0 && unrecordedEmployeesForMonth.length === 0 ? (
            <EmptyState
              title="No Salary Records"
              description="Add employees first, then record or mark monthly salaries here."
            />
          ) : (
            <>
              {salaries.map((sal) => (
                <View
                  key={sal.id}
                  style={[styles.empCard, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder, padding: 14 }]}
                >
                  <View style={styles.nameRow}>
                    <View style={{ flex: 1 }}>
                      <Text style={[styles.empName, { color: colors.textPrimary }]}>
                        {sal.employee_name || `Employee #${sal.employee_id}`}
                      </Text>
                      <Text style={[styles.empMeta, { color: colors.textSecondary }]}>
                        {sal.employee_role || ''} • {sal.employee_code || ''} • {sal.salary_month}
                      </Text>
                    </View>
                    <View
                      style={[
                        styles.statusPill,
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
                        style={[
                          styles.statusPillText,
                          { color: sal.status === 'paid' ? '#2EAD64' : '#E53935' },
                        ]}
                      >
                        {sal.status === 'paid' ? 'PAID' : 'UNPAID'}
                      </Text>
                    </View>
                  </View>

                  <View style={styles.salDetailRow}>
                    <Text style={[styles.salAmt, { color: colors.textPrimary }]}>
                      Net: {formatCurrency(sal.net_salary)}
                    </Text>
                    <Text style={{ fontSize: 12, color: colors.textSecondary }}>
                      Base {formatCurrency(sal.base_salary)}
                      {sal.bonus > 0 ? ` + Bonus ${formatCurrency(sal.bonus)}` : ''}
                      {sal.deductions > 0 ? ` - Ded ${formatCurrency(sal.deductions)}` : ''}
                    </Text>
                  </View>
                  {sal.payment_date ? (
                    <Text style={{ fontSize: 12, color: '#2EAD64', marginTop: 4 }}>
                      Paid on {sal.payment_date} via {sal.payment_method || 'CASH'}
                    </Text>
                  ) : null}

                  <View style={[styles.cardActions, { borderTopColor: colors.borderLight, marginTop: 10 }]}>
                    <TouchableOpacity
                      style={styles.actionBtn}
                      onPress={() => handleQuickToggleSalaryStatus(sal)}
                    >
                      <AppIcon
                        name={sal.status === 'paid' ? 'close' : 'check'}
                        size={14}
                        color={sal.status === 'paid' ? '#E53935' : '#2EAD64'}
                      />
                      <Text
                        style={[
                          styles.actionBtnText,
                          { color: sal.status === 'paid' ? '#E53935' : '#2EAD64' },
                        ]}
                      >
                        {sal.status === 'paid' ? 'Mark Unpaid' : 'Mark Paid'}
                      </Text>
                    </TouchableOpacity>
                    <TouchableOpacity
                      style={styles.actionBtn}
                      onPress={() => {
                        const emp = employees.find((e) => e.id === sal.employee_id);
                        if (emp) openRecordSalaryModal(emp, sal);
                      }}
                    >
                      <AppIcon name="edit" size={14} color={brandColors.primaryOrange} />
                      <Text style={[styles.actionBtnText, { color: brandColors.primaryOrange }]}>
                        Edit Entry
                      </Text>
                    </TouchableOpacity>
                  </View>
                </View>
              ))}

              {unrecordedEmployeesForMonth.length > 0 && (
                <View style={{ marginTop: 10 }}>
                  <Text style={[styles.subSectionTitle, { color: colors.textSecondary }]}>
                    PENDING RECORD FOR {salaryMonth}
                  </Text>
                  {unrecordedEmployeesForMonth.map((emp) => (
                    <View
                      key={emp.id}
                      style={[
                        styles.empCard,
                        {
                          backgroundColor: colors.cardBg,
                          borderColor: colors.cardBorder,
                          padding: 12,
                          flexDirection: 'row',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                        },
                      ]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={[styles.empName, { color: colors.textPrimary }]}>{emp.name}</Text>
                        <Text style={{ fontSize: 12, color: colors.textSecondary }}>
                          {emp.role} • Base {formatCurrency(emp.salary)}
                        </Text>
                      </View>
                      <TouchableOpacity
                        style={[styles.smallOrangeBtn, { backgroundColor: brandColors.primaryOrange }]}
                        onPress={() => openRecordSalaryModal(emp)}
                      >
                        <Text style={styles.smallOrangeBtnText}>Record / Pay</Text>
                      </TouchableOpacity>
                    </View>
                  ))}
                </View>
              )}
            </>
          )}
        </ScrollView>
      )}

      {/* TAB 3: LEAVE REQUESTS */}
      {activeTab === 'leaves' && (
        <FlatList
          data={leaves}
          keyExtractor={(item) => String(item.id)}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              colors={[brandColors.primaryOrange]}
            />
          }
          contentContainerStyle={{ padding: 14, paddingBottom: 32 + insets.bottom }}
          ListHeaderComponent={
            <View style={[styles.filterRow, { marginBottom: 12 }]}>
              {[
                { k: 'pending', l: `Pending (${leaveCounts.pending})` },
                { k: 'approved', l: `Approved (${leaveCounts.approved})` },
                { k: 'rejected', l: `Rejected (${leaveCounts.rejected})` },
                { k: 'all', l: 'All' },
              ].map((it) => {
                const active = leaveFilter === it.k;
                return (
                  <TouchableOpacity
                    key={it.k}
                    onPress={() => setLeaveFilter(it.k as any)}
                    style={[
                      styles.chip,
                      {
                        backgroundColor: active ? brandColors.primaryOrange : colors.surface,
                        borderColor: active ? brandColors.primaryOrange : colors.border,
                      },
                    ]}
                  >
                    <Text style={[styles.chipText, { color: active ? '#FFFFFF' : colors.textSecondary }]}>
                      {it.l}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>
          }
          ListEmptyComponent={
            leavesLoading ? (
              <View style={styles.centerLoader}>
                <ActivityIndicator size="large" color={brandColors.primaryOrange} />
              </View>
            ) : (
              <EmptyState
                title="No Leave Requests"
                description="Employee leave requests will appear here for your approval."
              />
            )
          }
          renderItem={({ item }) => {
            const stColor =
              item.status === 'approved'
                ? '#2EAD64'
                : item.status === 'rejected'
                ? '#E53935'
                : '#F57C00';
            const stBg =
              item.status === 'approved'
                ? isDark
                  ? '#143624'
                  : '#EAF8F0'
                : item.status === 'rejected'
                ? isDark
                  ? '#3B191B'
                  : '#FFEBEE'
                : isDark
                ? '#3D240E'
                : '#FFF3E0';

            return (
              <View
                style={[styles.empCard, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder, padding: 14 }]}
              >
                <View style={styles.nameRow}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.empName, { color: colors.textPrimary }]}>
                      {item.employee_name || `Employee #${item.employee_id}`}
                    </Text>
                    <Text style={[styles.empMeta, { color: colors.textSecondary }]}>
                      {item.employee_role} • {item.leave_type.toUpperCase()} LEAVE • {item.days_count} day(s)
                    </Text>
                  </View>
                  <View style={[styles.statusPill, { backgroundColor: stBg }]}>
                    <Text style={[styles.statusPillText, { color: stColor }]}>
                      {item.status.toUpperCase()}
                    </Text>
                  </View>
                </View>

                <Text style={{ fontSize: 12.5, fontWeight: '700', color: colors.textPrimary, marginTop: 8 }}>
                  {item.start_date} → {item.end_date}
                </Text>
                <Text style={{ fontSize: 13, color: colors.textSecondary, marginTop: 4 }}>
                  {item.reason}
                </Text>
                {item.owner_remark ? (
                  <Text style={{ fontSize: 12, color: brandColors.primaryOrange, marginTop: 6 }}>
                    Owner Remark: {item.owner_remark}
                  </Text>
                ) : null}

                {item.status === 'pending' && (
                  <View style={[styles.cardActions, { borderTopColor: colors.borderLight, marginTop: 10 }]}>
                    <TouchableOpacity
                      style={[styles.leaveActionBtn, { backgroundColor: '#EAF8F0' }]}
                      onPress={() => openReviewModal(item, 'approved')}
                    >
                      <AppIcon name="check" size={14} color="#2EAD64" />
                      <Text style={{ fontSize: 13, fontWeight: '700', color: '#2EAD64' }}>Approve</Text>
                    </TouchableOpacity>
                    <TouchableOpacity
                      style={[styles.leaveActionBtn, { backgroundColor: '#FFEBEE' }]}
                      onPress={() => openReviewModal(item, 'rejected')}
                    >
                      <AppIcon name="close" size={14} color="#E53935" />
                      <Text style={{ fontSize: 13, fontWeight: '700', color: '#E53935' }}>Reject</Text>
                    </TouchableOpacity>
                  </View>
                )}
              </View>
            );
          }}
        />
      )}

      {/* ADD / EDIT EMPLOYEE MODAL */}
      <Modal visible={showEmpModal} animationType="slide" transparent onRequestClose={() => setShowEmpModal(false)}>
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <View style={styles.modalHeader}>
              <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
                {editingEmp ? 'Edit Employee' : 'Add New Employee'}
              </Text>
              <TouchableOpacity onPress={() => setShowEmpModal(false)}>
                <AppIcon name="close" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>
            <ScrollView showsVerticalScrollIndicator={false}>
              <AppInput
                label="Full Name"
                required
                placeholder="Enter employee name"
                value={formName}
                onChangeText={setFormName}
              />
              <AppInput
                label="Phone Number"
                required
                placeholder="10-digit mobile number"
                keyboardType="phone-pad"
                value={formPhone}
                onChangeText={setFormPhone}
              />
              <AppInput
                label="Email Address"
                placeholder="employee@example.com (for login)"
                keyboardType="email-address"
                autoCapitalize="none"
                value={formEmail}
                onChangeText={setFormEmail}
              />
              <AppInput
                label="Address"
                placeholder="Residential address"
                value={formAddress}
                onChangeText={setFormAddress}
              />

              <Text style={[styles.fieldLabel, { color: colors.textPrimary }]}>Job Role</Text>
              <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginBottom: 10 }}>
                <View style={styles.filterRow}>
                  {ROLE_OPTIONS.map((r) => {
                    const active = formRole.toLowerCase() === r.toLowerCase();
                    return (
                      <TouchableOpacity
                        key={r}
                        onPress={() => setFormRole(r)}
                        style={[
                          styles.chip,
                          {
                            backgroundColor: active ? brandColors.primaryOrange : colors.background,
                            borderColor: active ? brandColors.primaryOrange : colors.border,
                          },
                        ]}
                      >
                        <Text style={[styles.chipText, { color: active ? '#FFFFFF' : colors.textSecondary }]}>
                          {r}
                        </Text>
                      </TouchableOpacity>
                    );
                  })}
                </View>
              </ScrollView>
              <AppInput
                label="Custom Role Title"
                placeholder="e.g. Senior Cashier"
                value={formRole}
                onChangeText={setFormRole}
              />
              <AppInput
                label="Monthly Salary (₹)"
                placeholder="e.g. 15000"
                keyboardType="numeric"
                value={formSalary}
                onChangeText={setFormSalary}
              />
              <CalendarDatePicker
                label="Joining Date"
                placeholder="Select joining date"
                value={formJoinDate}
                onChange={setFormJoinDate}
              />
              <AppInput
                label="Notes"
                placeholder="Shift timing or responsibilities"
                value={formNotes}
                onChangeText={setFormNotes}
              />

              {!editingEmp && (
                <View style={[styles.switchRow, { borderColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.switchTitle, { color: colors.textPrimary }]}>
                      Generate Login Credentials
                    </Text>
                    <Text style={{ fontSize: 12, color: colors.textSecondary }}>
                      Create an instant login password for this employee
                    </Text>
                  </View>
                  <Switch
                    value={formGenCreds}
                    onValueChange={setFormGenCreds}
                    trackColor={{ false: colors.border, true: '#FDBA74' }}
                    thumbColor={formGenCreds ? brandColors.primaryOrange : '#94A3B8'}
                  />
                </View>
              )}

              <View style={{ marginTop: 12, gap: 10 }}>
                <AppButton
                  title={editingEmp ? 'Update Employee' : 'Save Employee'}
                  onPress={handleSaveEmployee}
                  loading={submittingEmp}
                />
              </View>
            </ScrollView>
          </View>
        </View>
      </Modal>

      {/* GENERATE / DISPLAY CREDENTIALS MODAL */}
      <Modal
        visible={Boolean(credModalEmp)}
        animationType="fade"
        transparent
        onRequestClose={() => setCredModalEmp(null)}
      >
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <View style={styles.modalHeader}>
              <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
                Employee Login Credentials
              </Text>
              <TouchableOpacity onPress={() => setCredModalEmp(null)}>
                <AppIcon name="close" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>

            {credModalEmp && (
              <View>
                <Text style={{ fontSize: 13, color: colors.textSecondary, marginBottom: 12 }}>
                  Employee: <Text style={{ fontWeight: '800', color: colors.textPrimary }}>{credModalEmp.name}</Text> ({credModalEmp.employee_code})
                </Text>

                {generatedCreds ? (
                  <View style={[styles.credBox, { backgroundColor: isDark ? '#143624' : '#ECFDF5', borderColor: '#2EAD64' }]}>
                    <Text style={{ fontSize: 13, fontWeight: '800', color: '#2EAD64', marginBottom: 8 }}>
                      Credentials Ready — Share Securely
                    </Text>
                    <Text style={[styles.credLine, { color: colors.textPrimary }]}>
                      Login Email: {generatedCreds.login_email}
                    </Text>
                    <Text style={[styles.credLine, { color: colors.textPrimary }]}>
                      Password: {generatedCreds.temporary_password}
                    </Text>
                    <Text style={{ fontSize: 11.5, color: colors.textSecondary, marginTop: 8 }}>
                      Save or share this password now. For security, passwords are hashed and cannot be viewed again.
                    </Text>
                  </View>
                ) : (
                  <>
                    <AppInput
                      label="Login Email"
                      required
                      placeholder="employee@example.com"
                      keyboardType="email-address"
                      autoCapitalize="none"
                      value={credEmail}
                      onChangeText={setCredEmail}
                    />
                    <View
                      style={{
                        borderRadius: 10,
                        borderWidth: 1,
                        borderColor: colors.borderLight,
                        backgroundColor: colors.background,
                        padding: 10,
                        marginBottom: 4,
                      }}
                    >
                      <Text style={{ fontSize: 12, color: colors.textSecondary, lineHeight: 17 }}>
                        A strong temporary password is generated automatically and shown only once after creation.
                      </Text>
                    </View>
                  </>
                )}

                <View style={{ marginTop: 12, gap: 10 }}>
                  {!generatedCreds ? (
                    <AppButton
                      title={credModalEmp.has_login ? 'Reset & Generate Password' : 'Generate Login Credentials'}
                      onPress={handleGenerateCredentials}
                      loading={generatingCreds}
                    />
                  ) : (
                    <AppButton title="Done" onPress={() => setCredModalEmp(null)} />
                  )}
                </View>
              </View>
            )}
          </View>
        </View>
      </Modal>

      {/* RECORD / PAY SALARY MODAL */}
      <Modal
        visible={showSalaryModal}
        animationType="slide"
        transparent
        onRequestClose={() => setShowSalaryModal(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <View style={styles.modalHeader}>
              <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
                Salary Payment — {salTargetEmp?.name}
              </Text>
              <TouchableOpacity onPress={() => setShowSalaryModal(false)}>
                <AppIcon name="close" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>
            <ScrollView showsVerticalScrollIndicator={false}>
              <CalendarDatePicker
                label="Salary Month"
                mode="month"
                required
                value={salMonthInput}
                onChange={setSalMonthInput}
              />
              <AppInput
                label="Base Salary (₹)"
                keyboardType="numeric"
                value={salBase}
                onChangeText={setSalBase}
              />
              <View style={{ flexDirection: 'row', gap: 10 }}>
                <View style={{ flex: 1 }}>
                  <AppInput label="Bonus (₹)" keyboardType="numeric" value={salBonus} onChangeText={setSalBonus} />
                </View>
                <View style={{ flex: 1 }}>
                  <AppInput
                    label="Deductions (₹)"
                    keyboardType="numeric"
                    value={salDeductions}
                    onChangeText={setSalDeductions}
                  />
                </View>
              </View>

              <View style={[styles.netBox, { backgroundColor: isDark ? '#3D240E' : '#FFF3E0' }]}>
                <Text style={{ fontSize: 13, fontWeight: '700', color: colors.textSecondary }}>Net Payable</Text>
                <Text style={{ fontSize: 18, fontWeight: '900', color: brandColors.primaryOrange }}>
                  {formatCurrency(computedNetSalary)}
                </Text>
              </View>

              <Text style={[styles.fieldLabel, { color: colors.textPrimary }]}>Payment Status</Text>
              <View style={[styles.filterRow, { marginBottom: 12 }]}>
                {(['paid', 'unpaid'] as const).map((st) => {
                  const active = salStatus === st;
                  return (
                    <TouchableOpacity
                      key={st}
                      onPress={() => setSalStatus(st)}
                      style={[
                        styles.chip,
                        {
                          backgroundColor: active ? brandColors.primaryOrange : colors.background,
                          borderColor: active ? brandColors.primaryOrange : colors.border,
                        },
                      ]}
                    >
                      <Text style={[styles.chipText, { color: active ? '#FFFFFF' : colors.textSecondary }]}>
                        {st === 'paid' ? 'Paid' : 'Unpaid'}
                      </Text>
                    </TouchableOpacity>
                  );
                })}
              </View>

              {salStatus === 'paid' && (
                <>
                  <CalendarDatePicker
                    label="Payment Date"
                    placeholder="Select payment date"
                    value={salPayDate}
                    onChange={setSalPayDate}
                  />
                  <Text style={[styles.fieldLabel, { color: colors.textPrimary }]}>Payment Method</Text>
                  <View style={[styles.filterRow, { marginBottom: 12 }]}>
                    {PAYMENT_METHODS.map((pm) => {
                      const active = salMethod === pm;
                      return (
                        <TouchableOpacity
                          key={pm}
                          onPress={() => setSalMethod(pm)}
                          style={[
                            styles.chip,
                            {
                              backgroundColor: active ? brandColors.primaryOrange : colors.background,
                              borderColor: active ? brandColors.primaryOrange : colors.border,
                            },
                          ]}
                        >
                          <Text style={[styles.chipText, { color: active ? '#FFFFFF' : colors.textSecondary }]}>
                            {pm.replace('_', ' ')}
                          </Text>
                        </TouchableOpacity>
                      );
                    })}
                  </View>
                </>
              )}

              <AppInput label="Notes" placeholder="Optional remark" value={salNotes} onChangeText={setSalNotes} />

              <AppButton title="Save Salary Record" onPress={handleSaveSalary} loading={savingSalary} />
            </ScrollView>
          </View>
        </View>
      </Modal>

      {/* LEAVE REVIEW MODAL */}
      <Modal
        visible={Boolean(reviewingLeave)}
        animationType="fade"
        transparent
        onRequestClose={() => setReviewingLeave(null)}
      >
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <View style={styles.modalHeader}>
              <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
                {reviewAction === 'approved' ? 'Approve Leave' : 'Reject Leave'}
              </Text>
              <TouchableOpacity onPress={() => setReviewingLeave(null)}>
                <AppIcon name="close" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>
            {reviewingLeave && (
              <>
                <Text style={{ fontSize: 13, color: colors.textSecondary, marginBottom: 12 }}>
                  {reviewingLeave.employee_name} • {reviewingLeave.start_date} to {reviewingLeave.end_date} ({reviewingLeave.days_count} day(s))
                </Text>
                <AppInput
                  label="Remark (Optional)"
                  placeholder="Add note for employee"
                  value={reviewRemark}
                  onChangeText={setReviewRemark}
                />
                <AppButton
                  title={reviewAction === 'approved' ? 'Confirm Approve' : 'Confirm Reject'}
                  variant={reviewAction === 'approved' ? 'primary' : 'danger'}
                  onPress={handleConfirmLeaveReview}
                  loading={submittingReview}
                />
              </>
            )}
          </View>
        </View>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  root: { flex: 1 },
  headerAddBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 10,
  },
  headerAddText: { color: '#FFFFFF', fontSize: 13, fontWeight: '800' },
  tabBar: {
    flexDirection: 'row',
    borderBottomWidth: 1,
    paddingHorizontal: 12,
  },
  tabItem: {
    flex: 1,
    alignItems: 'center',
    paddingVertical: 12,
  },
  tabLabel: { fontSize: 13, fontWeight: '800' },
  summaryBar: {
    flexDirection: 'row',
    borderRadius: 14,
    borderWidth: 1,
    paddingVertical: 12,
    paddingHorizontal: 10,
    marginBottom: 12,
  },
  summaryBox: {
    flex: 1,
    alignItems: 'center',
  },
  summaryBoxMiddle: {
    borderLeftWidth: 1,
    borderRightWidth: 1,
  },
  summaryLabel: {
    fontSize: 10,
    fontWeight: '700',
    textTransform: 'uppercase',
  },
  summaryVal: {
    fontSize: 16,
    fontWeight: '800',
    marginTop: 2,
  },
  summarySub: {
    fontSize: 10,
    marginTop: 1,
  },
  kpiRow: { flexDirection: 'row', gap: 10, marginBottom: 12 },
  kpiCard: {
    flex: 1,
    borderRadius: 14,
    borderWidth: 1,
    padding: 12,
  },
  kpiLabel: { fontSize: 11, fontWeight: '700', marginBottom: 4 },
  kpiVal: { fontSize: 16, fontWeight: '900' },
  searchBox: {
    flexDirection: 'row',
    alignItems: 'center',
    borderRadius: 12,
    borderWidth: 1,
    paddingHorizontal: 12,
    height: 44,
    gap: 8,
    marginBottom: 10,
  },
  searchInput: { flex: 1, fontSize: 14, paddingVertical: 0 },
  filterRow: { flexDirection: 'row', gap: 8, flexWrap: 'wrap' },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
    borderWidth: 1,
  },
  chipText: { fontSize: 12, fontWeight: '700' },
  empCard: {
    borderRadius: 16,
    borderWidth: 1,
    marginBottom: 12,
    padding: 0,
    overflow: 'hidden',
  },
  empTopRow: {
    flexDirection: 'row',
    padding: 14,
    gap: 12,
  },
  avatar: {
    width: 46,
    height: 46,
    borderRadius: 12,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: { fontSize: 16, fontWeight: '900' },
  nameRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  empName: { fontSize: 15.5, fontWeight: '800', flex: 1 },
  empMeta: { fontSize: 12, marginTop: 2 },
  statusPill: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 8,
  },
  statusPillText: { fontSize: 10.5, fontWeight: '800' },
  badgeStrip: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    marginTop: 8,
  },
  miniBadge: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 6,
  },
  miniBadgeText: { fontSize: 11, fontWeight: '700' },
  cardActions: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderTopWidth: 1,
    paddingHorizontal: 12,
    paddingVertical: 9,
    gap: 6,
  },
  actionBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingVertical: 4,
    paddingHorizontal: 4,
  },
  actionBtnText: { fontSize: 12, fontWeight: '700' },
  centerLoader: { padding: 40, alignItems: 'center', gap: 10 },
  loaderText: { fontSize: 13, fontWeight: '600' },
  monthBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderRadius: 14,
    borderWidth: 1,
    padding: 12,
    marginBottom: 12,
  },
  monthArrow: { padding: 6 },
  monthTitle: { fontSize: 16, fontWeight: '900' },
  salDetailRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 8,
  },
  salAmt: { fontSize: 15, fontWeight: '800' },
  subSectionTitle: {
    fontSize: 11.5,
    fontWeight: '800',
    letterSpacing: 0.5,
    marginBottom: 8,
  },
  smallOrangeBtn: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 10,
  },
  smallOrangeBtnText: { color: '#FFFFFF', fontSize: 12, fontWeight: '800' },
  leaveActionBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    paddingVertical: 8,
    borderRadius: 10,
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'center',
    padding: 16,
  },
  modalCard: {
    borderRadius: 20,
    padding: 18,
    maxHeight: '88%',
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 14,
  },
  modalTitle: { fontSize: 17, fontWeight: '900' },
  fieldLabel: { fontSize: 13, fontWeight: '700', marginBottom: 8 },
  switchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    borderTopWidth: 1,
    gap: 12,
  },
  switchTitle: { fontSize: 14, fontWeight: '700' },
  credBox: {
    borderRadius: 14,
    borderWidth: 1,
    padding: 14,
  },
  credLine: { fontSize: 14, fontWeight: '700', marginBottom: 4 },
  netBox: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 12,
    borderRadius: 12,
    marginBottom: 12,
  },
});

export default EmployeeManagementScreen;
