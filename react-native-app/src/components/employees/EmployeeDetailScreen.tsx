import React, { useState, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Switch,
  ActivityIndicator,
  Alert,
  Modal,
} from 'react-native';
import { useNavigation, useRoute } from '@react-navigation/native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';
import { useFocusEffect } from '../../stores/grocery/grocery_components/hooks/useFocusEffect';
import { useToast } from '../common/ToastProvider';
import { useAuth } from '../../navigation/context/AuthContext';
import employeeService from '../../services/employeeService';
import {
  Employee,
  EmployeeCredentialsResponse,
  EmployeePermissionsMap,
  PermissionAction,
  PermissionModule,
} from '../../api/types';
import AppHeader from '../../stores/grocery/grocery_components/components/layout/AppHeader';
import AppButton from '../../stores/grocery/grocery_components/components/common/AppButton';
import AppInput from '../../stores/grocery/grocery_components/components/common/AppInput';
import AppIcon from '../../stores/grocery/grocery_components/components/icons/AppIcon';
import EmptyState from '../../stores/grocery/grocery_components/components/common/EmptyState';
import { formatCurrency } from '../../stores/grocery/grocery_components/utils/formatters';
import {
  PERMISSION_ACTIONS_META,
  PERMISSION_MODULES_META,
  createEmptyPermissions,
  getPresetPermissions,
} from './permissionConfig';

export const EmployeeDetailScreen: React.FC = () => {
  const navigation = useNavigation<any>();
  const route = useRoute<any>();
  const insets = useSafeAreaInsets();
  const { colors, brandColors, isDark } = useTheme();
  const { showToast } = useToast();
  const { isOwner } = useAuth();

  const employeeId = Number(route.params?.employeeId);

  const [employee, setEmployee] = useState<Employee | null>(null);
  const [permissions, setPermissions] = useState<EmployeePermissionsMap>(createEmptyPermissions());
  const [loading, setLoading] = useState(true);
  const [savingPerms, setSavingPerms] = useState(false);

  // Credentials modal
  const [showCredModal, setShowCredModal] = useState(false);
  const [credEmail, setCredEmail] = useState('');
  const [credPassword, setCredPassword] = useState('');
  const [generatedCreds, setGeneratedCreds] = useState<EmployeeCredentialsResponse | null>(null);
  const [generatingCreds, setGeneratingCreds] = useState(false);

  const loadDetail = useCallback(async () => {
    if (!employeeId) return;
    try {
      const data = await employeeService.getEmployeeDetail(employeeId);
      setEmployee(data);
      setPermissions(data.permissions || createEmptyPermissions());
      setCredEmail(data.login_email || data.email || '');
    } catch (err: any) {
      showToast(err?.message || 'Failed to load employee details', 'error');
    } finally {
      setLoading(false);
    }
  }, [employeeId, showToast]);

  useFocusEffect(
    useCallback(() => {
      if (isOwner) loadDetail();
    }, [isOwner, loadDetail])
  );

  const togglePermission = (mod: PermissionModule, act: PermissionAction, value: boolean) => {
    setPermissions((prev) => {
      const cur = prev[mod] || { view: false, add: false, update: false, delete: false };
      const updated = { ...cur, [act]: value };
      return { ...prev, [mod]: updated };
    });
  };

  const applyPreset = (preset: 'cashier' | 'manager' | 'inventory' | 'view_only' | 'clear') => {
    setPermissions(getPresetPermissions(preset));
    showToast(`Applied ${preset.replace('_', ' ')} preset — tap Save Permissions`, 'info');
  };

  const handleSavePermissions = async () => {
    if (!employee) return;
    setSavingPerms(true);
    try {
      const res = await employeeService.updatePermissions(employee.id, permissions);
      setPermissions(res.permissions);
      showToast('Permissions saved and enforced');
    } catch (err: any) {
      showToast(err?.message || 'Failed to save permissions', 'error');
    } finally {
      setSavingPerms(false);
    }
  };

  const handleToggleActive = async () => {
    if (!employee) return;
    try {
      const updated = await employeeService.toggleStatus(employee.id, !employee.is_active);
      setEmployee((prev) => (prev ? { ...prev, is_active: updated.is_active } : updated));
      showToast(updated.is_active ? 'Account activated' : 'Account deactivated');
    } catch (err: any) {
      showToast(err?.message || 'Failed to update status', 'error');
    }
  };

  const handleGenerateCredentials = async () => {
    if (!employee || !credEmail.trim()) {
      showToast('Login email is required', 'error');
      return;
    }
    setGeneratingCreds(true);
    try {
      const creds = await employeeService.generateCredentials(employee.id, {
        email: credEmail.trim().toLowerCase(),
        password: credPassword.trim() || undefined,
      });
      setGeneratedCreds(creds);
      showToast('Credentials generated securely');
      await loadDetail();
    } catch (err: any) {
      showToast(err?.message || 'Failed to generate credentials', 'error');
    } finally {
      setGeneratingCreds(false);
    }
  };

  const handleDelete = () => {
    if (!employee) return;
    Alert.alert('Delete Employee', `Remove ${employee.name} from staff?`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          try {
            await employeeService.deleteEmployee(employee.id);
            showToast('Employee deleted');
            navigation.goBack();
          } catch (err: any) {
            showToast(err?.message || 'Delete failed', 'error');
          }
        },
      },
    ]);
  };

  if (!isOwner) {
    return (
      <View style={[styles.root, { backgroundColor: colors.background }]}>
        <AppHeader title="Employee Details" showBack />
        <EmptyState title="Owner Access Required" description="You do not have permission to view this page." />
      </View>
    );
  }

  return (
    <View style={[styles.root, { backgroundColor: colors.background }]}>
      <AppHeader
        title={employee?.name || 'Employee Profile'}
        subtitle={employee ? `${employee.role} • ${employee.employee_code}` : ''}
        showBack
      />

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={brandColors.primaryOrange} />
        </View>
      ) : !employee ? (
        <EmptyState title="Employee Not Found" description="This employee may have been removed." />
      ) : (
        <ScrollView contentContainerStyle={{ padding: 14, paddingBottom: 40 + insets.bottom }}>
          {/* Profile Card */}
          <View style={[styles.card, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
            <View style={styles.profileTop}>
              <View style={{ flex: 1 }}>
                <Text style={[styles.empTitle, { color: colors.textPrimary }]}>{employee.name}</Text>
                <Text style={{ fontSize: 13, color: colors.textSecondary, marginTop: 2 }}>
                  {employee.role} • {employee.employee_code}
                </Text>
              </View>
              <View style={{ alignItems: 'flex-end' }}>
                <Text style={{ fontSize: 11, color: colors.textSecondary, marginBottom: 4 }}>
                  {employee.is_active ? 'Account Active' : 'Deactivated'}
                </Text>
                <Switch
                  value={employee.is_active}
                  onValueChange={handleToggleActive}
                  trackColor={{ false: colors.border, true: '#FDBA74' }}
                  thumbColor={employee.is_active ? brandColors.primaryOrange : '#94A3B8'}
                />
              </View>
            </View>

            <View style={[styles.infoGrid, { borderTopColor: colors.borderLight }]}>
              <Text style={[styles.infoLine, { color: colors.textPrimary }]}>Phone: {employee.phone}</Text>
              <Text style={[styles.infoLine, { color: colors.textPrimary }]}>
                Email: {employee.email || 'Not set'}
              </Text>
              <Text style={[styles.infoLine, { color: colors.textPrimary }]}>
                Monthly Salary: {formatCurrency(employee.salary)}
              </Text>
              {employee.joining_date ? (
                <Text style={[styles.infoLine, { color: colors.textPrimary }]}>
                  Joining Date: {employee.joining_date}
                </Text>
              ) : null}
              {employee.address ? (
                <Text style={[styles.infoLine, { color: colors.textSecondary }]}>
                  Address: {employee.address}
                </Text>
              ) : null}
            </View>

            <View style={styles.btnRow}>
              <View style={{ flex: 1 }}>
                <AppButton
                  title={employee.has_login ? 'Reset Credentials' : 'Generate Login'}
                  variant="secondary"
                  onPress={() => {
                    setGeneratedCreds(null);
                    setCredPassword('');
                    setShowCredModal(true);
                  }}
                />
              </View>
              <View style={{ flex: 1 }}>
                <AppButton title="Delete Staff" variant="danger" onPress={handleDelete} />
              </View>
            </View>
          </View>

          {/* Role-Based Permissions Matrix */}
          <View style={[styles.card, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
            <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
              Role-Based Access Permissions
            </Text>
            <Text style={{ fontSize: 12.5, color: colors.textSecondary, marginBottom: 12 }}>
              Control which pages and actions this employee can access. Applied to both app UI and backend APIs.
            </Text>

            {/* Quick Presets */}
            <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginBottom: 14 }}>
              <View style={{ flexDirection: 'row', gap: 8 }}>
                {[
                  { key: 'cashier', label: 'Cashier Preset' },
                  { key: 'inventory', label: 'Stock Staff' },
                  { key: 'manager', label: 'Manager' },
                  { key: 'view_only', label: 'View Only' },
                  { key: 'clear', label: 'Disable All' },
                ].map((pr) => (
                  <TouchableOpacity
                    key={pr.key}
                    onPress={() => applyPreset(pr.key as any)}
                    style={[
                      styles.presetChip,
                      {
                        backgroundColor: isDark ? '#3D240E' : '#FFF3E0',
                        borderColor: brandColors.primaryOrange,
                      },
                    ]}
                  >
                    <Text style={{ fontSize: 12, fontWeight: '700', color: brandColors.primaryOrange }}>
                      {pr.label}
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
            </ScrollView>

            {PERMISSION_MODULES_META.map((mod) => {
              const modPerm = permissions[mod.key] || {
                view: false,
                add: false,
                update: false,
                delete: false,
              };
              return (
                <View key={mod.key} style={[styles.permModuleBox, { borderColor: colors.borderLight }]}>
                  <View style={styles.permModuleHeader}>
                    <View style={[styles.dot, { backgroundColor: mod.color }]} />
                    <View style={{ flex: 1 }}>
                      <Text style={[styles.permModuleTitle, { color: colors.textPrimary }]}>{mod.label}</Text>
                      <Text style={{ fontSize: 11.5, color: colors.textSecondary }}>{mod.description}</Text>
                    </View>
                  </View>

                  <View style={styles.actionsGrid}>
                    {PERMISSION_ACTIONS_META.map((act) => {
                      const enabled = Boolean(modPerm[act.key]);
                      return (
                        <View key={act.key} style={styles.switchCell}>
                          <Text style={{ fontSize: 11.5, fontWeight: '700', color: colors.textSecondary }}>
                            {act.label}
                          </Text>
                          <Switch
                            value={enabled}
                            onValueChange={(v) => togglePermission(mod.key, act.key, v)}
                            trackColor={{ false: colors.border, true: '#FDBA74' }}
                            thumbColor={enabled ? brandColors.primaryOrange : '#94A3B8'}
                          />
                        </View>
                      );
                    })}
                  </View>
                </View>
              );
            })}

            <View style={{ marginTop: 14 }}>
              <AppButton title="Save Permissions" onPress={handleSavePermissions} loading={savingPerms} />
            </View>
          </View>

          {/* Recent Salary History */}
          <View style={[styles.card, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
            <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>Recent Salary History</Text>
            {(employee.salary_history || []).length === 0 ? (
              <Text style={{ fontSize: 13, color: colors.textSecondary }}>No salary records yet.</Text>
            ) : (
              (employee.salary_history || []).map((sal) => (
                <View key={sal.id} style={[styles.histRow, { borderTopColor: colors.borderLight }]}>
                  <View>
                    <Text style={{ fontSize: 14, fontWeight: '800', color: colors.textPrimary }}>
                      {sal.salary_month} • {formatCurrency(sal.net_salary)}
                    </Text>
                    <Text style={{ fontSize: 12, color: colors.textSecondary }}>
                      {sal.payment_date ? `Paid on ${sal.payment_date}` : 'Unpaid'}
                    </Text>
                  </View>
                  <Text
                    style={{
                      fontSize: 12,
                      fontWeight: '800',
                      color: sal.status === 'paid' ? '#2EAD64' : '#E53935',
                    }}
                  >
                    {sal.status.toUpperCase()}
                  </Text>
                </View>
              ))
            )}
          </View>

          {/* Recent Leave History */}
          <View style={[styles.card, { backgroundColor: colors.cardBg, borderColor: colors.cardBorder }]}>
            <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>Leave History</Text>
            {(employee.leave_history || []).length === 0 ? (
              <Text style={{ fontSize: 13, color: colors.textSecondary }}>No leave requests submitted.</Text>
            ) : (
              (employee.leave_history || []).map((lv) => (
                <View key={lv.id} style={[styles.histRow, { borderTopColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={{ fontSize: 13.5, fontWeight: '800', color: colors.textPrimary }}>
                      {lv.start_date} → {lv.end_date} ({lv.days_count}d)
                    </Text>
                    <Text style={{ fontSize: 12, color: colors.textSecondary }}>{lv.reason}</Text>
                  </View>
                  <Text
                    style={{
                      fontSize: 12,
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
              ))
            )}
          </View>
        </ScrollView>
      )}

      {/* Credentials Modal */}
      <Modal visible={showCredModal} transparent animationType="fade" onRequestClose={() => setShowCredModal(false)}>
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <View style={styles.modalHeader}>
              <Text style={{ fontSize: 17, fontWeight: '900', color: colors.textPrimary }}>
                Generate Credentials
              </Text>
              <TouchableOpacity onPress={() => setShowCredModal(false)}>
                <AppIcon name="close" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>
            {generatedCreds ? (
              <View style={[styles.credBox, { backgroundColor: isDark ? '#143624' : '#ECFDF5', borderColor: '#2EAD64' }]}>
                <Text style={{ fontSize: 13, fontWeight: '800', color: '#2EAD64', marginBottom: 6 }}>
                  Share Credentials Securely
                </Text>
                <Text style={{ fontSize: 14, fontWeight: '700', color: colors.textPrimary }}>
                  Email: {generatedCreds.login_email}
                </Text>
                <Text style={{ fontSize: 14, fontWeight: '700', color: colors.textPrimary, marginTop: 4 }}>
                  Password: {generatedCreds.temporary_password}
                </Text>
                <View style={{ marginTop: 12 }}>
                  <AppButton title="Done" onPress={() => setShowCredModal(false)} />
                </View>
              </View>
            ) : (
              <>
                <AppInput
                  label="Login Email"
                  required
                  keyboardType="email-address"
                  autoCapitalize="none"
                  value={credEmail}
                  onChangeText={setCredEmail}
                />
                <AppInput
                  label="Custom Password (Optional)"
                  placeholder="Leave blank to auto-generate"
                  value={credPassword}
                  onChangeText={setCredPassword}
                />
                <AppButton
                  title="Generate Secure Password"
                  onPress={handleGenerateCredentials}
                  loading={generatingCreds}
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
  center: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  card: {
    borderRadius: 18,
    borderWidth: 1,
    padding: 16,
    marginBottom: 14,
  },
  profileTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  empTitle: { fontSize: 18, fontWeight: '900' },
  infoGrid: {
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    gap: 5,
  },
  infoLine: { fontSize: 13.5, fontWeight: '600' },
  btnRow: { flexDirection: 'row', gap: 10, marginTop: 14 },
  sectionTitle: { fontSize: 16, fontWeight: '900', marginBottom: 6 },
  presetChip: {
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 20,
    borderWidth: 1,
  },
  permModuleBox: {
    borderWidth: 1,
    borderRadius: 14,
    padding: 12,
    marginBottom: 10,
  },
  permModuleHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 10,
  },
  dot: { width: 10, height: 10, borderRadius: 5 },
  permModuleTitle: { fontSize: 14.5, fontWeight: '800' },
  actionsGrid: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  switchCell: {
    alignItems: 'center',
    gap: 4,
  },
  histRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 10,
    borderTopWidth: 1,
    gap: 10,
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'center',
    padding: 18,
  },
  modalCard: { borderRadius: 20, padding: 18 },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  credBox: { borderRadius: 12, borderWidth: 1, padding: 14 },
});

export default EmployeeDetailScreen;
