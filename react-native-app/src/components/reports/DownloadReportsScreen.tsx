import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
} from 'react-native';
import { useRoute } from '@react-navigation/native';
import apiClient from '../../api/apiClient';
import Endpoints from '../../api/endpoints';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';
import { useToast } from '../common/ToastProvider';
import AppHeader from '../../stores/grocery/grocery_components/components/layout/AppHeader';
import AppCard from '../../stores/grocery/grocery_components/components/common/AppCard';
import AppButton from '../../stores/grocery/grocery_components/components/common/AppButton';
import AppIcon from '../../stores/grocery/grocery_components/components/icons/AppIcon';
import CalendarDatePicker from '../common/CalendarDatePicker';
import { downloadReportPdfFile } from '../../utils/whatsappShare';
import { formatCurrency } from '../../stores/grocery/grocery_components/utils/formatters';

interface ReportCheckboxOption {
  key: string;
  label: string;
  description: string;
}

const REPORT_SECTION_OPTIONS: ReportCheckboxOption[] = [
  {
    key: 'summary',
    label: 'Report Summary',
    description: 'Sales total, net profit, expenses, salary paid, stock & incoming values',
  },
  {
    key: 'bills',
    label: 'Bills & Payment Details',
    description: 'All bills, customer names, payment methods, paid & due amounts',
  },
  {
    key: 'customers',
    label: 'Customer Sales & Dues',
    description: 'Customer-wise bill counts, total sales, paid & pending balances',
  },
  {
    key: 'suppliers',
    label: 'Supplier Purchases & Payments',
    description: 'Supplier-wise orders, purchase totals, payments made & pending dues',
  },
  {
    key: 'expenses',
    label: 'Store Expense Details',
    description: 'Itemized expenses with categories, payment modes & notes',
  },
  {
    key: 'employees',
    label: 'Employee Salary Details',
    description: 'Staff salary payments, paid dates, pending payouts & roles',
  },
  {
    key: 'low_stock',
    label: 'Low-Stock & Inventory Valuation',
    description: 'Stock cost/retail valuation, incoming stock & low-stock alert items',
  },
];

const toLocalYmd = (d: Date): string => {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
};

export const DownloadReportsScreen: React.FC = () => {
  const route = useRoute<any>();
  const { colors, brandColors, isDark } = useTheme();
  const { showToast } = useToast();

  const todayYmd = useMemo(() => toLocalYmd(new Date()), []);
  const initialStart = route.params?.startDate || todayYmd;
  const initialEnd = route.params?.endDate || initialStart;

  const [dateMode, setDateMode] = useState<'single' | 'range'>(
    initialStart === initialEnd ? 'single' : 'range'
  );
  const [singleDate, setSingleDate] = useState<string>(initialStart);
  const [startDate, setStartDate] = useState<string>(initialStart);
  const [endDate, setEndDate] = useState<string>(initialEnd);

  const [selectedSections, setSelectedSections] = useState<Record<string, boolean>>(() => {
    const map: Record<string, boolean> = {};
    REPORT_SECTION_OPTIONS.forEach((s) => {
      map[s.key] = true;
    });
    return map;
  });

  const [previewSummary, setPreviewSummary] = useState<any>(null);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [downloading, setDownloading] = useState(false);

  const activeStart = dateMode === 'single' ? singleDate : startDate;
  const activeEnd = dateMode === 'single' ? singleDate : endDate >= startDate ? endDate : startDate;

  const loadPreview = useCallback(async () => {
    setLoadingPreview(true);
    try {
      const res = await apiClient.get<any>(Endpoints.REPORTS.COMPREHENSIVE, {
        params: {
          period: dateMode === 'single' ? 'day' : 'custom',
          start_date: activeStart,
          end_date: activeEnd,
        },
      });
      setPreviewSummary(res);
    } catch {
      // Non-fatal preview
    } finally {
      setLoadingPreview(false);
    }
  }, [dateMode, activeStart, activeEnd]);

  useEffect(() => {
    loadPreview();
  }, [loadPreview]);

  const selectedKeys = useMemo(
    () => REPORT_SECTION_OPTIONS.filter((s) => selectedSections[s.key]).map((s) => s.key),
    [selectedSections]
  );

  const allSelected = selectedKeys.length === REPORT_SECTION_OPTIONS.length;

  const toggleAllSections = () => {
    const target = !allSelected;
    const next: Record<string, boolean> = {};
    REPORT_SECTION_OPTIONS.forEach((s) => {
      next[s.key] = target;
    });
    setSelectedSections(next);
  };

  const toggleSection = (key: string) => {
    setSelectedSections((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const applyQuickPreset = (days: number | 'month') => {
    const now = new Date();
    const end = toLocalYmd(now);
    if (days === 1) {
      setDateMode('single');
      setSingleDate(end);
      return;
    }
    setDateMode('range');
    if (days === 'month') {
      const start = new Date(now.getFullYear(), now.getMonth(), 1);
      setStartDate(toLocalYmd(start));
      setEndDate(end);
      return;
    }
    const start = new Date(now);
    start.setDate(start.getDate() - Math.max(0, days - 1));
    setStartDate(toLocalYmd(start));
    setEndDate(end);
  };

  const handleDownloadPdf = async () => {
    if (selectedKeys.length === 0) {
      showToast('Select at least one report section to include in the PDF.', 'error');
      return;
    }
    setDownloading(true);
    try {
      const fname =
        activeStart === activeEnd
          ? `TulsiMart_Report_${activeStart}.pdf`
          : `TulsiMart_Report_${activeStart}_to_${activeEnd}.pdf`;

      const res = await downloadReportPdfFile({
        endpoint: Endpoints.REPORTS.DOWNLOAD_PDF,
        queryParams: {
          period: dateMode === 'single' ? 'day' : 'custom',
          start_date: activeStart,
          end_date: activeEnd,
          sections: selectedKeys.join(','),
        },
        fileName: fname,
      });

      if (res.ok) {
        showToast('PDF Report ready!', 'success');
      } else {
        showToast(res.error || 'Could not generate PDF report.', 'error');
      }
    } finally {
      setDownloading(false);
    }
  };

  const cards = previewSummary?.summary_cards || {};
  const invSec = previewSummary?.sections?.inventory || {};

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <AppHeader
        title="Download Reports"
        subtitle="Select dates & sections for PDF export"
        showBack
      />

      <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={styles.scrollContent}>
        {/* Step 1: Date Selection Card */}
        <AppCard style={styles.card}>
          <Text style={[styles.cardTitle, { color: colors.textPrimary }]}>1. Select Date / Period</Text>

          <View style={[styles.modeBar, { backgroundColor: colors.background, borderColor: colors.border }]}>
            <TouchableOpacity
              onPress={() => setDateMode('single')}
              style={[
                styles.modeBtn,
                dateMode === 'single' && { backgroundColor: brandColors.primaryOrange },
              ]}
            >
              <Text
                style={[
                  styles.modeText,
                  { color: dateMode === 'single' ? '#FFFFFF' : colors.textSecondary },
                ]}
              >
                Single Day
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              onPress={() => setDateMode('range')}
              style={[
                styles.modeBtn,
                dateMode === 'range' && { backgroundColor: brandColors.primaryOrange },
              ]}
            >
              <Text
                style={[
                  styles.modeText,
                  { color: dateMode === 'range' ? '#FFFFFF' : colors.textSecondary },
                ]}
              >
                Multi-Day Range
              </Text>
            </TouchableOpacity>
          </View>

          <View style={styles.presetRow}>
            {[
              { label: 'Today', fn: () => applyQuickPreset(1) },
              { label: 'Last 7 Days', fn: () => applyQuickPreset(7) },
              { label: 'This Month', fn: () => applyQuickPreset('month') },
            ].map((pr) => (
              <TouchableOpacity
                key={pr.label}
                onPress={pr.fn}
                style={[
                  styles.presetChip,
                  { backgroundColor: isDark ? '#3D240E' : '#FFF3E0', borderColor: brandColors.primaryOrange + '55' },
                ]}
              >
                <Text style={{ fontSize: 12, fontWeight: '700', color: brandColors.primaryOrange }}>
                  {pr.label}
                </Text>
              </TouchableOpacity>
            ))}
          </View>

          {dateMode === 'single' ? (
            <CalendarDatePicker
              label="Report Date"
              required
              value={singleDate}
              maxDate={todayYmd}
              onChange={(d) => d && setSingleDate(d)}
            />
          ) : (
            <View style={styles.rangeRow}>
              <View style={{ flex: 1 }}>
                <CalendarDatePicker
                  label="Start Date"
                  required
                  value={startDate}
                  maxDate={todayYmd}
                  onChange={(d) => {
                    if (!d) return;
                    setStartDate(d);
                    if (endDate < d) setEndDate(d);
                  }}
                />
              </View>
              <View style={{ flex: 1 }}>
                <CalendarDatePicker
                  label="End Date"
                  required
                  value={endDate}
                  minDate={startDate}
                  maxDate={todayYmd}
                  onChange={(d) => d && setEndDate(d)}
                />
              </View>
            </View>
          )}

          {/* Live Period Snapshot */}
          <View
            style={[
              styles.snapshotBox,
              {
                backgroundColor: isDark ? colors.surfaceSubtle || colors.background : '#FFF8F1',
                borderColor: brandColors.primaryOrange + '35',
              },
            ]}
          >
            {loadingPreview ? (
              <ActivityIndicator size="small" color={brandColors.primaryOrange} />
            ) : (
              <View style={styles.snapRow}>
                <View style={styles.snapCol}>
                  <Text style={[styles.snapLbl, { color: colors.textMuted }]}>Bills / Sales</Text>
                  <Text style={[styles.snapVal, { color: brandColors.primaryOrange }]}>
                    {cards.total_bills || 0} ({formatCurrency(cards.total_sales_revenue || 0)})
                  </Text>
                </View>
                <View style={styles.snapCol}>
                  <Text style={[styles.snapLbl, { color: colors.textMuted }]}>Net Profit</Text>
                  <Text
                    style={[
                      styles.snapVal,
                      { color: Number(cards.total_profit || 0) >= 0 ? '#16A34A' : '#DC2626' },
                    ]}
                  >
                    {formatCurrency(cards.total_profit || 0)}
                  </Text>
                </View>
                <View style={styles.snapCol}>
                  <Text style={[styles.snapLbl, { color: colors.textMuted }]}>Low Stock</Text>
                  <Text style={[styles.snapVal, { color: colors.textPrimary }]}>
                    {invSec.low_stock_count || 0} items
                  </Text>
                </View>
              </View>
            )}
          </View>
        </AppCard>

        {/* Step 2: Select Report Sections via Checkboxes */}
        <AppCard style={styles.card}>
          <View style={styles.secHeader}>
            <View>
              <Text style={[styles.cardTitle, { color: colors.textPrimary, marginBottom: 2 }]}>
                2. Select Report Sections
              </Text>
              <Text style={{ fontSize: 12, color: colors.textSecondary }}>
                {selectedKeys.length} of {REPORT_SECTION_OPTIONS.length} selected
              </Text>
            </View>
            <TouchableOpacity
              onPress={toggleAllSections}
              style={[
                styles.selectAllBtn,
                { borderColor: brandColors.primaryOrange, backgroundColor: brandColors.primaryOrange + '12' },
              ]}
            >
              <Text style={{ fontSize: 12, fontWeight: '800', color: brandColors.primaryOrange }}>
                {allSelected ? 'Clear All' : 'Select All'}
              </Text>
            </TouchableOpacity>
          </View>

          {REPORT_SECTION_OPTIONS.map((opt) => {
            const checked = Boolean(selectedSections[opt.key]);
            return (
              <TouchableOpacity
                key={opt.key}
                activeOpacity={0.75}
                onPress={() => toggleSection(opt.key)}
                style={[
                  styles.checkRow,
                  {
                    borderColor: checked ? brandColors.primaryOrange + '60' : colors.borderLight,
                    backgroundColor: checked
                      ? isDark
                        ? '#2B1B0E'
                        : '#FFF9F2'
                      : colors.background,
                  },
                ]}
              >
                <View
                  style={[
                    styles.checkbox,
                    {
                      borderColor: checked ? brandColors.primaryOrange : colors.border,
                      backgroundColor: checked ? brandColors.primaryOrange : 'transparent',
                    },
                  ]}
                >
                  {checked && <AppIcon name="check" size={14} color="#FFFFFF" />}
                </View>
                <View style={{ flex: 1 }}>
                  <Text style={[styles.checkLabel, { color: colors.textPrimary }]}>{opt.label}</Text>
                  <Text style={[styles.checkDesc, { color: colors.textSecondary }]}>
                    {opt.description}
                  </Text>
                </View>
              </TouchableOpacity>
            );
          })}
        </AppCard>

        {/* Step 3: Download PDF */}
        <AppButton
          title={`Download PDF Report (${selectedKeys.length} Sections)`}
          onPress={handleDownloadPdf}
          loading={downloading}
          disabled={selectedKeys.length === 0 || downloading}
          icon={<AppIcon name="FileText" size={18} color="#FFFFFF" />}
          style={{ marginTop: 4 }}
        />
      </ScrollView>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1 },
  scrollContent: { padding: 16, paddingBottom: 40 },
  card: { marginBottom: 14 },
  cardTitle: { fontSize: 15.5, fontWeight: '800', marginBottom: 12 },
  modeBar: {
    flexDirection: 'row',
    borderRadius: 12,
    borderWidth: 1,
    padding: 4,
    marginBottom: 12,
  },
  modeBtn: {
    flex: 1,
    paddingVertical: 9,
    borderRadius: 9,
    alignItems: 'center',
  },
  modeText: { fontSize: 13, fontWeight: '800' },
  presetRow: {
    flexDirection: 'row',
    gap: 8,
    marginBottom: 14,
  },
  presetChip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    borderWidth: 1,
  },
  rangeRow: { flexDirection: 'row', gap: 10 },
  snapshotBox: {
    borderRadius: 12,
    borderWidth: 1,
    padding: 12,
    marginTop: 6,
  },
  snapRow: { flexDirection: 'row', justifyContent: 'space-between', gap: 8 },
  snapCol: { flex: 1 },
  snapLbl: { fontSize: 10.5, fontWeight: '700', textTransform: 'uppercase' },
  snapVal: { fontSize: 13, fontWeight: '800', marginTop: 3 },
  secHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  selectAllBtn: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 14,
    borderWidth: 1,
  },
  checkRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    borderRadius: 12,
    borderWidth: 1,
    padding: 12,
    marginBottom: 8,
  },
  checkbox: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 1.8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkLabel: { fontSize: 13.5, fontWeight: '800' },
  checkDesc: { fontSize: 11.5, marginTop: 2, lineHeight: 16 },
});

export default DownloadReportsScreen;
