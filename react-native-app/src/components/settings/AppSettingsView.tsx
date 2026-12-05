import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  Switch,
  TouchableOpacity,
  Alert,
  Modal,
  Share,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import apiClient from '../../api/apiClient';
import storage from '../../api/storage';
import { clearQueryCache } from '../../api/query';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';
import { useAuth } from '../../navigation/context/AuthContext';
import { useSettings } from '../../navigation/context/SettingsContext';
import { useStore } from '../../navigation/context/StoreContext';
import { useToast } from '../common/ToastProvider';
import CalendarDatePicker from '../common/CalendarDatePicker';
import AppHeader from '../../stores/grocery/grocery_components/components/layout/AppHeader';
import AppCard from '../../stores/grocery/grocery_components/components/common/AppCard';
import AppButton from '../../stores/grocery/grocery_components/components/common/AppButton';
import AppInput from '../../stores/grocery/grocery_components/components/common/AppInput';
import AppDropdown from '../../stores/grocery/grocery_components/components/common/AppDropdown';
import AppIcon from '../../stores/grocery/grocery_components/components/icons/AppIcon';

export interface StorePrefixesShape {
  invoice_prefix: string;
  debit_customer_prefix: string;
  walk_in_customer_prefix: string;
  supplier_prefix: string;
  order_prefix: string;
  product_prefix: string;
  employee_prefix: string;
  return_prefix: string;
  refund_prefix: string;
  expense_prefix: string;
}

interface CsvFileEntry {
  section: string;
  filename: string;
  row_count: number;
  size_bytes: number;
  csv: string;
}

interface AppSettingsViewProps {
  storePrefixApi: {
    getPrefixes: () => Promise<StorePrefixesShape>;
    updatePrefixes: (data: Partial<StorePrefixesShape>) => Promise<StorePrefixesShape>;
  };
  settingsApi: {
    getShopSettings: () => Promise<any>;
    updateShopSettings: (data: any) => Promise<any>;
  };
}

const LANGUAGES = [
  { label: 'English', value: 'en' },
  { label: 'Hindi (हिंदी)', value: 'hi' },
  { label: 'Gujarati (ગુજરાતી)', value: 'gu' },
];

const CURRENCIES = [
  { label: '₹ - Indian Rupee (INR)', value: 'INR' },
  { label: '$ - US Dollar (USD)', value: 'USD' },
  { label: '€ - Euro (EUR)', value: 'EUR' },
];

const TEMPLATE_LABELS: Record<string, string> = {
  modern_orange: 'Modern Orange',
  classic_clean: 'Classic Clean',
  thermal_compact: 'Thermal Compact',
  minimal_gst: 'Minimal GST',
  executive_striped: 'Executive Banner',
  royal_boxed: 'Royal Boxed',
};

const BACKUP_SECTION_OPTIONS = [
  { key: 'products', label: 'Products' },
  { key: 'customers', label: 'Customers' },
  { key: 'suppliers', label: 'Suppliers' },
  { key: 'bills', label: 'Bills & Items' },
  { key: 'employees', label: 'Employees' },
  { key: 'expenses', label: 'Expenses' },
  { key: 'settings_prefixes', label: 'Settings & Prefixes' },
] as const;

const RESTORE_SECTION_OPTIONS = [
  { label: 'Suppliers (Restore before Products)', value: 'suppliers' },
  { label: 'Customers (Restore before Bills)', value: 'customers' },
  { label: 'Products', value: 'products' },
  { label: 'Bills / Invoices', value: 'bills' },
  { label: 'Bill Items', value: 'bill_items' },
  { label: 'Employees', value: 'employees' },
  { label: 'Expenses', value: 'expenses' },
  { label: 'Store Settings & Prefixes', value: 'settings_prefixes' },
];

const REQUIRED_CSV_HEADERS: Record<string, string[]> = {
  suppliers: ['supplier_code', 'store_name'],
  customers: ['customer_code', 'name'],
  products: ['product_code', 'name'],
  bills: ['invoice_code', 'grand_total'],
  bill_items: ['invoice_code', 'product_name', 'qty'],
  employees: ['name', 'phone'],
  expenses: ['category', 'amount'],
  settings_prefixes: ['record_type', 'key', 'value'],
};

export const AppSettingsView: React.FC<AppSettingsViewProps> = ({
  storePrefixApi,
  settingsApi,
}) => {
  const navigation = useNavigation<any>();
  const { colors, brandColors, isDark } = useTheme();
  const { logout, isOwner, user } = useAuth();
  const {
    theme,
    language,
    currency,
    billSoundEnabled,
    invoiceTemplate,
    invoicePreferences,
    setTheme,
    setLanguage,
    setCurrency,
    setBillSoundEnabled,
    playBillSound,
  } = useSettings();
  const { currentStore, storeType } = useStore();
  const { showToast } = useToast();

  const [lowStockNotify, setLowStockNotify] = useState(true);
  const [expiryNotify, setExpiryNotify] = useState(true);
  const [prefixes, setPrefixes] = useState<StorePrefixesShape>({
    invoice_prefix: 'TM_INV_',
    debit_customer_prefix: 'TM_DC_',
    walk_in_customer_prefix: 'TM_WC_',
    supplier_prefix: 'TM_SUP_',
    order_prefix: 'TM_ORD_',
    product_prefix: 'TM_PRD_',
    employee_prefix: 'TM_EMP_',
    return_prefix: 'TM_RET_',
    refund_prefix: 'TM_REF_',
    expense_prefix: 'TM_EXP_',
  });
  const [savingPrefixes, setSavingPrefixes] = useState(false);
  const [showPrefixModal, setShowPrefixModal] = useState(false);
  const [clearingCache, setClearingCache] = useState(false);

  // CSV Backup & Restore states
  const [backupStartDate, setBackupStartDate] = useState('');
  const [backupEndDate, setBackupEndDate] = useState('');
  const [selectedSections, setSelectedSections] = useState<string[]>([
    'products',
    'customers',
    'suppliers',
    'bills',
    'employees',
    'expenses',
    'settings_prefixes',
  ]);
  const [exportingCsv, setExportingCsv] = useState(false);
  const [exportedFiles, setExportedFiles] = useState<Record<string, CsvFileEntry> | null>(null);
  const [showExportModal, setShowExportModal] = useState(false);

  const [showRestoreModal, setShowRestoreModal] = useState(false);
  const [restoreSection, setRestoreSection] = useState('products');
  const [restoreCsvText, setRestoreCsvText] = useState('');
  const [restoringCsv, setRestoringCsv] = useState(false);

  const loadSettingsMeta = useCallback(async () => {
    try {
      const [pfxRes, shopRes] = await Promise.all([
        storePrefixApi.getPrefixes().catch(() => null),
        settingsApi.getShopSettings().catch(() => null),
      ]);
      if (pfxRes) setPrefixes(pfxRes);
      if (shopRes) {
        if (typeof shopRes.low_stock_alerts === 'boolean') {
          setLowStockNotify(shopRes.low_stock_alerts);
        }
        if (typeof shopRes.expiry_alerts === 'boolean') {
          setExpiryNotify(shopRes.expiry_alerts);
        }
      }
    } catch {}
  }, [storePrefixApi, settingsApi]);

  useEffect(() => {
    loadSettingsMeta();
  }, [loadSettingsMeta]);

  const handleSavePrefixes = async () => {
    setSavingPrefixes(true);
    try {
      await storePrefixApi.updatePrefixes(prefixes);
      setShowPrefixModal(false);
      showToast('Document prefixes updated.', 'success');
    } catch (err: any) {
      Alert.alert('Update Failed', err?.response?.data?.detail || err?.message || 'Unable to update prefixes.');
    } finally {
      setSavingPrefixes(false);
    }
  };

  const handleToggleNotify = async (key: 'low_stock_alerts' | 'expiry_alerts', val: boolean) => {
    if (key === 'low_stock_alerts') setLowStockNotify(val);
    else setExpiryNotify(val);
    try {
      await settingsApi.updateShopSettings({ [key]: val });
    } catch {}
  };

  const toggleBackupSection = (secKey: string) => {
    setSelectedSections((prev) =>
      prev.includes(secKey) ? prev.filter((k) => k !== secKey) : [...prev, secKey]
    );
  };

  const toggleSelectAllSections = () => {
    if (selectedSections.length === BACKUP_SECTION_OPTIONS.length) {
      setSelectedSections([]);
    } else {
      setSelectedSections(BACKUP_SECTION_OPTIONS.map((s) => s.key));
    }
  };

  const handleExportCsvBackup = async () => {
    if (!isOwner) {
      Alert.alert('Restricted', 'Only the store owner can export CSV backups.');
      return;
    }
    if (selectedSections.length === 0) {
      showToast('Select at least one backup section.', 'error');
      return;
    }
    if (backupStartDate && backupEndDate && backupEndDate < backupStartDate) {
      showToast('End date cannot be earlier than start date.', 'error');
      return;
    }

    setExportingCsv(true);
    try {
      const params: Record<string, string> = {
        sections: selectedSections.join(','),
      };
      if (backupStartDate) params.start_date = backupStartDate;
      if (backupEndDate) params.end_date = backupEndDate;

      const res: any = await apiClient.get('/settings/backup/export-csv', { params });
      const data = res?.data ?? res;
      const filesMap = data?.files || {};
      if (!Object.keys(filesMap).length) {
        showToast('No backup files were returned.', 'error');
        return;
      }
      setExportedFiles(filesMap);
      setShowExportModal(true);
      showToast(`Prepared ${Object.keys(filesMap).length} separate CSV file(s).`, 'success');
    } catch (err: any) {
      Alert.alert('CSV Backup Error', err?.response?.data?.detail || err?.message || 'Unable to export CSV backup.');
    } finally {
      setExportingCsv(false);
    }
  };

  const handleShareCsvFile = async (entry: CsvFileEntry) => {
    try {
      await Share.share({
        title: entry.filename,
        message: entry.csv,
      });
    } catch (err: any) {
      showToast(err?.message || 'Unable to share CSV file.', 'error');
    }
  };

  const handleShareAllCsvs = async () => {
    if (!exportedFiles) return;
    const entries = Object.values(exportedFiles);
    const bundledText = entries
      .map((e) => `===== ${e.filename} (${e.row_count} rows) =====\n${e.csv}`)
      .join('\n\n');
    try {
      await Share.share({
        title: 'Tulsi Mart CSV Backup Files',
        message: bundledText,
      });
    } catch (err: any) {
      showToast(err?.message || 'Unable to share CSV backup.', 'error');
    }
  };

  const validateCsvBeforeUpload = (section: string, csvText: string): string | null => {
    const trimmed = csvText.replace(/^\uFEFF/, '').trim();
    if (!trimmed) return 'Please paste or provide CSV content.';
    const firstLine = trimmed.split(/\r?\n/)[0] || '';
    const cols = firstLine.split(',').map((c) => c.trim().replace(/^"|"$/g, ''));
    const required = REQUIRED_CSV_HEADERS[section] || [];
    const missing = required.filter((r) => !cols.includes(r));
    if (missing.length > 0) {
      return `Invalid ${section} CSV header. Missing columns: ${missing.join(', ')}`;
    }
    return null;
  };

  const handleRestoreCsv = async () => {
    if (!isOwner) {
      Alert.alert('Restricted', 'Only the store owner can restore CSV backups.');
      return;
    }
    const validationErr = validateCsvBeforeUpload(restoreSection, restoreCsvText);
    if (validationErr) {
      Alert.alert('Validation Error', validationErr);
      return;
    }

    setRestoringCsv(true);
    try {
      const res: any = await apiClient.post('/settings/backup/restore-csv', {
        files: { [restoreSection]: restoreCsvText.trim() },
      });
      const data = res?.data ?? res;
      const restoredCnt = data?.restored?.[restoreSection] ?? 0;
      const skippedCnt = data?.skipped_duplicates?.[restoreSection] ?? 0;
      setShowRestoreModal(false);
      setRestoreCsvText('');
      await loadSettingsMeta();
      Alert.alert(
        'CSV Restore Complete',
        `Section: ${restoreSection}\nRestored: ${restoredCnt} record(s)\nDuplicates skipped: ${skippedCnt}`
      );
    } catch (err: any) {
      Alert.alert('Restore Failed', err?.response?.data?.detail || err?.message || 'Invalid CSV payload.');
    } finally {
      setRestoringCsv(false);
    }
  };

  const handleClearCache = () => {
    Alert.alert(
      'Clear Temporary Cache',
      'Refreshes cached catalog & analytics without logging you out. Continue?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Clear Cache',
          onPress: async () => {
            setClearingCache(true);
            try {
              clearQueryCache();
              await storage.removeItem('nmart_account_details');
              showToast('Temporary cache cleared.', 'success');
            } finally {
              setClearingCache(false);
            }
          },
        },
      ]
    );
  };

  const handleLogout = () => {
    Alert.alert('Logout', 'Are you sure you want to log out of Tulsi Mart?', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Logout',
        style: 'destructive',
        onPress: async () => {
          await logout().catch(() => null);
        },
      },
    ]);
  };

  const activeAccent = invoicePreferences?.accent_color || '#F57C00';

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <AppHeader
        title="App Settings"
        subtitle={currentStore?.name || 'Store Configuration'}
        showBack
      />

      <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={styles.scrollContent}>
        {/* Account & Store Overview Banner */}
        <View
          style={[
            styles.storeBanner,
            {
              backgroundColor: isDark ? '#2A1D12' : '#FFF7ED',
              borderColor: isDark ? '#5C3310' : '#FED7AA',
            },
          ]}
        >
          <View style={[styles.storeAvatar, { backgroundColor: brandColors.primaryOrange }]}>
            <AppIcon name="store" size={22} color="#FFFFFF" />
          </View>
          <View style={{ flex: 1 }}>
            <Text numberOfLines={1} style={[styles.storeTitle, { color: colors.textPrimary }]}>
              {currentStore?.name || 'Tulsi Mart Store'}
            </Text>
            <Text style={[styles.storeSub, { color: colors.textSecondary }]}>
              {storeType.replace('_', ' ').toUpperCase()} • {user?.email || 'Authenticated Session'}
            </Text>
          </View>
          <View
            style={[
              styles.rolePill,
              { backgroundColor: isOwner ? '#FF6D00' : '#475569' },
            ]}
          >
            <Text style={styles.rolePillText}>{isOwner ? 'OWNER' : 'STAFF'}</Text>
          </View>
        </View>

        {/* Appearance */}
        <AppCard>
          <View style={styles.sectionHeader}>
            <View style={[styles.sectionBadge, { backgroundColor: isDark ? '#3D240E' : '#FFF3E0' }]}>
              <AppIcon name="sun" size={16} color={brandColors.primaryOrange} />
            </View>
            <View>
              <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>Appearance</Text>
              <Text style={[styles.sectionSub, { color: colors.textSecondary }]}>
                Choose app color mode
              </Text>
            </View>
          </View>
          <View style={styles.themeRow}>
            {[
              { key: 'light', label: 'Light', icon: 'sun' as const },
              { key: 'dark', label: 'Dark', icon: 'moon' as const },
              { key: 'system', label: 'System', icon: 'settings' as const },
            ].map((item) => {
              const selected = theme === item.key;
              return (
                <TouchableOpacity
                  key={item.key}
                  onPress={() => setTheme(item.key as any)}
                  activeOpacity={0.8}
                  style={[
                    styles.themeChip,
                    {
                      backgroundColor: selected
                        ? brandColors.primaryOrange
                        : isDark
                        ? colors.surfaceSubtle
                        : '#F8FAFC',
                      borderColor: selected ? brandColors.primaryOrange : colors.border,
                    },
                  ]}
                >
                  <AppIcon
                    name={item.icon}
                    size={15}
                    color={selected ? '#FFFFFF' : colors.textSecondary}
                  />
                  <Text
                    style={[
                      styles.themeChipText,
                      { color: selected ? '#FFFFFF' : colors.textPrimary },
                    ]}
                  >
                    {item.label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>
        </AppCard>

        {/* Notifications & Sound */}
        <AppCard>
          <View style={styles.sectionHeader}>
            <View style={[styles.sectionBadge, { backgroundColor: isDark ? '#3D240E' : '#FFF3E0' }]}>
              <AppIcon name="bell" size={16} color={brandColors.primaryOrange} />
            </View>
            <View>
              <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>Alerts & Feedback</Text>
              <Text style={[styles.sectionSub, { color: colors.textSecondary }]}>
                Stock warnings & POS audio feedback
              </Text>
            </View>
          </View>

          <View style={[styles.switchRow, { borderBottomColor: colors.borderLight }]}>
            <View style={{ flex: 1, paddingRight: 10 }}>
              <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>Low Stock Alerts</Text>
              <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                Notify when items reach minimum threshold
              </Text>
            </View>
            <Switch
              value={lowStockNotify}
              onValueChange={(v) => handleToggleNotify('low_stock_alerts', v)}
              trackColor={{ false: '#CBD5E1', true: '#FED7AA' }}
              thumbColor={lowStockNotify ? brandColors.primaryOrange : '#F8FAFC'}
            />
          </View>

          <View style={[styles.switchRow, { borderBottomColor: colors.borderLight }]}>
            <View style={{ flex: 1, paddingRight: 10 }}>
              <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>Expiry Notifications</Text>
              <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                Highlight batches nearing expiry dates
              </Text>
            </View>
            <Switch
              value={expiryNotify}
              onValueChange={(v) => handleToggleNotify('expiry_alerts', v)}
              trackColor={{ false: '#CBD5E1', true: '#FED7AA' }}
              thumbColor={expiryNotify ? brandColors.primaryOrange : '#F8FAFC'}
            />
          </View>

          <View style={[styles.switchRow, { borderBottomWidth: 0, paddingBottom: 0 }]}>
            <View style={{ flex: 1, paddingRight: 10 }}>
              <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>Bill Sound Feedback</Text>
              <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                Play chime when a bill or payment completes
              </Text>
            </View>
            <Switch
              value={billSoundEnabled}
              onValueChange={(val) => {
                setBillSoundEnabled(val);
                settingsApi.updateShopSettings({ bill_sound_enabled: val }).catch(() => null);
                if (val) playBillSound();
              }}
              trackColor={{ false: '#CBD5E1', true: '#FED7AA' }}
              thumbColor={billSoundEnabled ? brandColors.primaryOrange : '#F8FAFC'}
            />
          </View>
        </AppCard>

        {/* Regional & Invoice Templates */}
        <AppCard>
          <View style={styles.sectionHeader}>
            <View style={[styles.sectionBadge, { backgroundColor: isDark ? '#1E293B' : '#EFF6FF' }]}>
              <AppIcon name="globe" size={16} color="#2563EB" />
            </View>
            <View>
              <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
                Regional & Invoice PDF Design
              </Text>
              <Text style={[styles.sectionSub, { color: colors.textSecondary }]}>
                Language, currency & invoice templates
              </Text>
            </View>
          </View>

          <AppDropdown
            label="Language"
            options={LANGUAGES}
            selectedValue={language}
            onSelect={setLanguage}
          />
          <View style={{ height: 10 }} />
          <AppDropdown
            label="Currency"
            options={CURRENCIES}
            selectedValue={currency}
            onSelect={setCurrency}
          />
          <View style={{ height: 12 }} />

          <TouchableOpacity
            activeOpacity={0.85}
            style={[
              styles.templateNavRow,
              {
                backgroundColor: isDark ? '#2D241C' : '#FFFBF7',
                borderColor: activeAccent,
              },
            ]}
            onPress={() => navigation.navigate('InvoiceTemplate')}
          >
            <View style={[styles.templateNavIcon, { backgroundColor: activeAccent }]}>
              <AppIcon name="file" size={18} color="#FFFFFF" />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>
                Invoice PDF Templates & Colors
              </Text>
              <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                Active: {TEMPLATE_LABELS[invoiceTemplate] || invoiceTemplate} • {activeAccent}
              </Text>
            </View>
            <AppIcon name="ChevronRight" size={18} color={activeAccent} />
          </TouchableOpacity>
        </AppCard>

        {/* Owner-Only CSV Backup & Restore */}
        {isOwner && (
          <AppCard>
            <View style={styles.sectionHeaderBetween}>
              <View style={styles.sectionHeaderLeft}>
                <View style={[styles.sectionBadge, { backgroundColor: isDark ? '#143624' : '#ECFDF5' }]}>
                  <AppIcon name="download" size={16} color="#16A34A" />
                </View>
                <View>
                  <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
                    CSV Backup & Restore
                  </Text>
                  <Text style={[styles.sectionSub, { color: colors.textSecondary }]}>
                    Read-only CSV copy export • Owner only
                  </Text>
                </View>
              </View>
              <TouchableOpacity
                onPress={toggleSelectAllSections}
                style={[styles.selectAllBtn, { borderColor: brandColors.primaryOrange }]}
              >
                <Text style={{ fontSize: 11.5, fontWeight: '700', color: brandColors.primaryOrange }}>
                  {selectedSections.length === BACKUP_SECTION_OPTIONS.length ? 'Clear All' : 'Select All'}
                </Text>
              </TouchableOpacity>
            </View>

            {/* Date Range */}
            <View style={styles.dateRangeRow}>
              <View style={{ flex: 1 }}>
                <CalendarDatePicker
                  label="From Date"
                  value={backupStartDate}
                  onChange={setBackupStartDate}
                  placeholder="All history"
                  allowClear
                />
              </View>
              <View style={{ flex: 1 }}>
                <CalendarDatePicker
                  label="To Date"
                  value={backupEndDate}
                  onChange={setBackupEndDate}
                  placeholder="Today"
                  minDate={backupStartDate || undefined}
                  allowClear
                />
              </View>
            </View>

            {/* Selectable Sections */}
            <Text style={[styles.subLabel, { color: colors.textSecondary }]}>
              Select Sections (1 separate CSV file per section)
            </Text>
            <View style={styles.chipsWrap}>
              {BACKUP_SECTION_OPTIONS.map((sec) => {
                const active = selectedSections.includes(sec.key);
                return (
                  <TouchableOpacity
                    key={sec.key}
                    onPress={() => toggleBackupSection(sec.key)}
                    style={[
                      styles.secChip,
                      {
                        backgroundColor: active
                          ? brandColors.primaryOrange
                          : isDark
                          ? colors.surfaceSubtle
                          : '#F8FAFC',
                        borderColor: active ? brandColors.primaryOrange : colors.border,
                      },
                    ]}
                  >
                    {active ? <AppIcon name="check" size={12} color="#FFFFFF" /> : null}
                    <Text
                      style={[
                        styles.secChipText,
                        { color: active ? '#FFFFFF' : colors.textPrimary },
                      ]}
                    >
                      {sec.label}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>

            <View style={styles.backupActions}>
              <AppButton
                title="Export CSV Files"
                loading={exportingCsv}
                onPress={handleExportCsvBackup}
                icon={<AppIcon name="download" size={16} color="#FFFFFF" />}
                fullWidth={false}
                style={{ flex: 1 }}
              />
              <AppButton
                title="Restore CSV"
                variant="outline"
                onPress={() => setShowRestoreModal(true)}
                icon={<AppIcon name="upload" size={16} color={brandColors.primaryOrange} />}
                fullWidth={false}
                style={{ flex: 1 }}
              />
            </View>
          </AppCard>
        )}

        {/* Store Configuration & Cache */}
        <AppCard>
          <View style={styles.sectionHeader}>
            <View style={[styles.sectionBadge, { backgroundColor: isDark ? '#1E293B' : '#F1F5F9' }]}>
              <AppIcon name="settings" size={16} color="#64748B" />
            </View>
            <View>
              <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>
                System & Identifiers
              </Text>
              <Text style={[styles.sectionSub, { color: colors.textSecondary }]}>
                Document numbering prefixes & app cache
              </Text>
            </View>
          </View>

          <View style={styles.actionStack}>
            <AppButton
              title="Configure Document Prefixes"
              variant="secondary"
              onPress={() => setShowPrefixModal(true)}
              icon={<AppIcon name="edit" size={16} color={brandColors.darkOrange} />}
            />
            <AppButton
              title="Clear Temporary Cache"
              variant="outline"
              loading={clearingCache}
              onPress={handleClearCache}
              icon={<AppIcon name="trash" size={16} color={brandColors.primaryOrange} />}
            />
          </View>
        </AppCard>

        {/* App Info */}
        <AppCard>
          <View style={styles.metaRow}>
            <Text style={[styles.metaLabel, { color: colors.textSecondary }]}>Application</Text>
            <Text style={[styles.metaValue, { color: colors.textPrimary }]}>Tulsi Mart</Text>
          </View>
          <View style={styles.metaRow}>
            <Text style={[styles.metaLabel, { color: colors.textSecondary }]}>Active Store Mode</Text>
            <Text style={[styles.metaValue, { color: brandColors.primaryOrange }]}>
              {storeType.replace('_', ' ').toUpperCase()}
            </Text>
          </View>
          <View style={[styles.metaRow, { paddingBottom: 0 }]}>
            <Text style={[styles.metaLabel, { color: colors.textSecondary }]}>Session Security</Text>
            <Text style={[styles.metaValue, { color: '#16A34A' }]}>3-Day Refresh Active</Text>
          </View>
        </AppCard>

        <AppButton
          title="Logout"
          variant="danger"
          onPress={handleLogout}
          icon={<AppIcon name="logout" size={18} color="#FFFFFF" />}
          style={{ marginTop: 6 }}
        />
      </ScrollView>

      {/* Prefix Modal */}
      <Modal
        visible={showPrefixModal}
        transparent
        animationType="slide"
        onRequestClose={() => setShowPrefixModal(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>Document ID Prefixes</Text>
            <ScrollView showsVerticalScrollIndicator={false}>
              <AppInput label="Invoice Prefix" value={prefixes.invoice_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, invoice_prefix: t })} />
              <AppInput label="Khata Customer Prefix" value={prefixes.debit_customer_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, debit_customer_prefix: t })} />
              <AppInput label="Walk-in Customer Prefix" value={prefixes.walk_in_customer_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, walk_in_customer_prefix: t })} />
              <AppInput label="Supplier Prefix" value={prefixes.supplier_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, supplier_prefix: t })} />
              <AppInput label="Purchase Order Prefix" value={prefixes.order_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, order_prefix: t })} />
              <AppInput label="Product Prefix" value={prefixes.product_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, product_prefix: t })} />
              <AppInput label="Employee Prefix" value={prefixes.employee_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, employee_prefix: t })} />
              <AppInput label="Return Prefix" value={prefixes.return_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, return_prefix: t })} />
              <AppInput label="Refund Prefix" value={prefixes.refund_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, refund_prefix: t })} />
              <AppInput label="Expense Prefix" value={prefixes.expense_prefix} onChangeText={(t) => setPrefixes({ ...prefixes, expense_prefix: t })} />
            </ScrollView>
            <View style={styles.modalActions}>
              <AppButton title="Cancel" variant="outline" onPress={() => setShowPrefixModal(false)} fullWidth={false} style={{ flex: 1 }} />
              <AppButton title="Save" onPress={handleSavePrefixes} loading={savingPrefixes} fullWidth={false} style={{ flex: 1 }} />
            </View>
          </View>
        </View>
      </Modal>

      {/* Exported CSV Files Modal */}
      <Modal
        visible={showExportModal && Boolean(exportedFiles)}
        transparent
        animationType="slide"
        onRequestClose={() => setShowExportModal(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
              Exported CSV Backup Files
            </Text>
            <Text style={[styles.sectionSub, { color: colors.textSecondary, marginBottom: 12 }]}>
              Original store records remain untouched. Save or share each CSV file below.
            </Text>
            <ScrollView showsVerticalScrollIndicator={false} style={{ maxHeight: 340 }}>
              {exportedFiles &&
                Object.values(exportedFiles).map((file) => (
                  <View
                    key={file.section}
                    style={[
                      styles.csvRowCard,
                      {
                        backgroundColor: isDark ? colors.background : '#F8FAFC',
                        borderColor: colors.border,
                      },
                    ]}
                  >
                    <View style={{ flex: 1 }}>
                      <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>
                        {file.filename}
                      </Text>
                      <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                        {file.row_count} row(s) • {(file.size_bytes / 1024).toFixed(1)} KB
                      </Text>
                    </View>
                    <TouchableOpacity
                      onPress={() => handleShareCsvFile(file)}
                      style={[styles.csvShareBtn, { backgroundColor: brandColors.primaryOrange }]}
                    >
                      <Text style={{ color: '#FFFFFF', fontWeight: '700', fontSize: 12 }}>
                        Save / Share
                      </Text>
                    </TouchableOpacity>
                  </View>
                ))}
            </ScrollView>
            <View style={styles.modalActions}>
              <AppButton
                title="Close"
                variant="outline"
                onPress={() => setShowExportModal(false)}
                fullWidth={false}
                style={{ flex: 1 }}
              />
              <AppButton
                title="Share All CSVs"
                onPress={handleShareAllCsvs}
                fullWidth={false}
                style={{ flex: 1.2 }}
              />
            </View>
          </View>
        </View>
      </Modal>

      {/* Restore CSV Modal */}
      <Modal
        visible={showRestoreModal}
        transparent
        animationType="slide"
        onRequestClose={() => setShowRestoreModal(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface }]}>
            <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
              Restore Backup from CSV
            </Text>
            <Text style={[styles.sectionSub, { color: colors.textSecondary, marginBottom: 10 }]}>
              Headers are validated automatically and duplicate records are skipped cleanly.
            </Text>
            <AppDropdown
              label="Target Section"
              options={RESTORE_SECTION_OPTIONS}
              selectedValue={restoreSection}
              onSelect={setRestoreSection}
            />
            <View style={{ height: 10 }} />
            <AppInput
              label={`CSV Content (${restoreSection})`}
              placeholder={`Required columns: ${(REQUIRED_CSV_HEADERS[restoreSection] || []).join(', ')}`}
              value={restoreCsvText}
              onChangeText={setRestoreCsvText}
              multiline
              numberOfLines={6}
            />
            <View style={styles.modalActions}>
              <AppButton
                title="Cancel"
                variant="outline"
                onPress={() => setShowRestoreModal(false)}
                fullWidth={false}
                style={{ flex: 1 }}
              />
              <AppButton
                title="Validate & Restore"
                onPress={handleRestoreCsv}
                loading={restoringCsv}
                fullWidth={false}
                style={{ flex: 1.3 }}
              />
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1 },
  scrollContent: { padding: 16, paddingBottom: 38 },
  storeBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    padding: 14,
    borderRadius: 16,
    borderWidth: 1,
    marginBottom: 14,
  },
  storeAvatar: {
    width: 44,
    height: 44,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  storeTitle: { fontSize: 16, fontWeight: '800' },
  storeSub: { fontSize: 12, marginTop: 2 },
  rolePill: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999 },
  rolePillText: { color: '#FFFFFF', fontSize: 10.5, fontWeight: '800' },
  sectionHeader: { flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 12 },
  sectionHeaderBetween: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  sectionHeaderLeft: { flexDirection: 'row', alignItems: 'center', gap: 10, flex: 1 },
  sectionBadge: {
    width: 34,
    height: 34,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sectionTitle: { fontSize: 15.5, fontWeight: '800' },
  sectionSub: { fontSize: 12, marginTop: 1 },
  selectAllBtn: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 5,
  },
  themeRow: { flexDirection: 'row', gap: 8 },
  themeChip: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    paddingVertical: 11,
    borderRadius: 12,
    borderWidth: 1,
  },
  themeChipText: { fontSize: 13, fontWeight: '700' },
  switchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 12,
    borderBottomWidth: 1,
  },
  rowTitle: { fontSize: 14, fontWeight: '700' },
  rowSub: { fontSize: 12, marginTop: 2 },
  actionStack: { gap: 4 },
  templateNavRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    padding: 12,
    borderRadius: 12,
    borderWidth: 1.5,
  },
  templateNavIcon: {
    width: 38,
    height: 38,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dateRangeRow: { flexDirection: 'row', gap: 10 },
  subLabel: { fontSize: 12.5, fontWeight: '700', marginBottom: 8 },
  chipsWrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 14 },
  secChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 11,
    paddingVertical: 7,
    borderRadius: 999,
    borderWidth: 1,
  },
  secChipText: { fontSize: 12.5, fontWeight: '700' },
  backupActions: { flexDirection: 'row', gap: 10 },
  csvRowCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    padding: 12,
    borderRadius: 12,
    borderWidth: 1,
    marginBottom: 8,
  },
  csvShareBtn: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
  },
  metaRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 6,
  },
  metaLabel: { fontSize: 13 },
  metaValue: { fontSize: 13, fontWeight: '700' },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'flex-end',
  },
  modalCard: {
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    padding: 20,
    maxHeight: '85%',
  },
  modalTitle: { fontSize: 17, fontWeight: '800', marginBottom: 8 },
  modalActions: { flexDirection: 'row', gap: 10, marginTop: 12 },
});

export default AppSettingsView;
