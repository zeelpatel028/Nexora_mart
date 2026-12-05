import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  RefreshControl,
  TouchableOpacity,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import apiClient from '../../api/apiClient';
import Endpoints from '../../api/endpoints';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';
import { useToast } from '../common/ToastProvider';
import AppHeader from '../../stores/grocery/grocery_components/components/layout/AppHeader';
import AppCard from '../../stores/grocery/grocery_components/components/common/AppCard';
import AppIcon from '../../stores/grocery/grocery_components/components/icons/AppIcon';
import CalendarDatePicker from '../common/CalendarDatePicker';
import SalesBarChart, { ChartDataPoint } from '../../stores/grocery/grocery_components/components/charts/SalesBarChart';
import { formatCurrency } from '../../stores/grocery/grocery_components/utils/formatters';
import { FullPageReportsSkeleton } from '../skeletons/FullPageSkeletons';

export type ReportPeriodKey = 'day' | 'week' | 'month' | 'year' | 'custom';
type ExpandSectionKey = 'bills' | 'customers' | 'suppliers' | 'expenses' | 'employees' | 'low_stock';

const PERIOD_TABS: { key: ReportPeriodKey; label: string }[] = [
  { key: 'day', label: 'Day' },
  { key: 'week', label: 'Week' },
  { key: 'month', label: 'Month' },
  { key: 'year', label: 'Year' },
  { key: 'custom', label: 'Custom' },
];

const toLocalYmd = (d: Date): string => {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
};

const computeDatesForPeriod = (p: ReportPeriodKey, customStart: string, customEnd: string) => {
  const today = new Date();
  const todayYmd = toLocalYmd(today);
  if (p === 'day') {
    const target = customStart || todayYmd;
    return { startDate: target, endDate: target };
  }
  if (p === 'week') {
    const start = new Date(today);
    start.setDate(start.getDate() - 6);
    return { startDate: toLocalYmd(start), endDate: todayYmd };
  }
  if (p === 'month') {
    const start = new Date(today.getFullYear(), today.getMonth(), 1);
    return { startDate: toLocalYmd(start), endDate: todayYmd };
  }
  if (p === 'year') {
    const start = new Date(today.getFullYear(), 0, 1);
    return { startDate: toLocalYmd(start), endDate: todayYmd };
  }
  const s = customStart || todayYmd;
  const e = customEnd && customEnd >= s ? customEnd : s;
  return { startDate: s, endDate: e };
};

export const SalesReportsView: React.FC = () => {
  const navigation = useNavigation<any>();
  const { colors, brandColors, isDark } = useTheme();
  const { showToast } = useToast();

  const todayYmd = useMemo(() => toLocalYmd(new Date()), []);
  const [period, setPeriod] = useState<ReportPeriodKey>('week');
  const [singleDay, setSingleDay] = useState<string>(todayYmd);
  const [customStart, setCustomStart] = useState<string>(() => {
    const d = new Date();
    d.setDate(d.getDate() - 6);
    return toLocalYmd(d);
  });
  const [customEnd, setCustomEnd] = useState<string>(todayYmd);

  const [report, setReport] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [expanded, setExpanded] = useState<Record<ExpandSectionKey, boolean>>({
    bills: false,
    customers: false,
    suppliers: false,
    expenses: false,
    employees: false,
    low_stock: false,
  });

  const activeRange = useMemo(
    () =>
      period === 'day'
        ? { startDate: singleDay, endDate: singleDay }
        : computeDatesForPeriod(period, customStart, customEnd),
    [period, singleDay, customStart, customEnd]
  );

  const loadReport = useCallback(async () => {
    try {
      const res = await apiClient.get<any>(Endpoints.REPORTS.COMPREHENSIVE, {
        params: {
          period,
          start_date: activeRange.startDate,
          end_date: activeRange.endDate,
        },
      });
      setReport(res);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || err?.message || 'Failed to load sales report.', 'error');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [period, activeRange.startDate, activeRange.endDate, showToast]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const onRefresh = () => {
    setRefreshing(true);
    loadReport();
  };

  const toggleExpand = (key: ExpandSectionKey) => {
    setExpanded((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const cards = report?.summary_cards || {};
  const sections = report?.sections || {};
  const billsSec = sections.bills || {};
  const custSec = sections.customers || {};
  const suppSec = sections.suppliers || {};
  const expSec = sections.expenses || {};
  const empSec = sections.employees || {};
  const invSec = sections.inventory || {};

  const chartData: ChartDataPoint[] = useMemo(() => {
    const trends = Array.isArray(report?.daily_trends) ? report.daily_trends : [];
    if (trends.length === 0) return [];
    const slice = trends.slice(-7);
    const maxVal = Math.max(...slice.map((t: any) => Number(t.sales || 0)));
    return slice.map((d: any) => ({
      label: String(d.date || '').length >= 10 ? String(d.date).slice(5) : String(d.date || ''),
      value: Number(d.sales || 0),
      highlight: Number(d.sales || 0) > 0 && Number(d.sales || 0) === maxVal,
    }));
  }, [report]);

  const summaryGrid = useMemo(
    () => [
      {
        label: 'Total Sales Revenue',
        value: formatCurrency(cards.total_sales_revenue || 0),
        sub: `${cards.total_bills || 0} bills`,
        icon: 'reports' as const,
        color: brandColors.primaryOrange,
        bg: isDark ? '#3D240E' : '#FFF3E0',
      },
      {
        label: 'Total Profit',
        value: formatCurrency(cards.total_profit || 0),
        sub: `Gross: ${formatCurrency(cards.gross_profit || 0)}`,
        icon: 'trending' as const,
        color: Number(cards.total_profit || 0) >= 0 ? '#16A34A' : '#DC2626',
        bg: Number(cards.total_profit || 0) >= 0 ? (isDark ? '#143624' : '#ECFDF5') : isDark ? '#3B191B' : '#FEF2F2',
      },
      {
        label: 'Total Bills',
        value: String(cards.total_bills || 0),
        sub: `Pending: ${formatCurrency(billsSec.pending_amount || 0)}`,
        icon: 'billing' as const,
        color: '#7C3AED',
        bg: isDark ? '#2B1F47' : '#F3EEFF',
      },
      {
        label: 'Total Customers',
        value: String(cards.total_customers || 0),
        sub: `${custSec.active_buyers_count || 0} purchased`,
        icon: 'Users' as const,
        color: '#2563EB',
        bg: isDark ? '#172C45' : '#EFF6FF',
      },
      {
        label: 'Total Suppliers',
        value: String(cards.total_suppliers || 0),
        sub: `Purchases: ${formatCurrency(suppSec.total_purchases || 0)}`,
        icon: 'suppliers' as const,
        color: '#0D9488',
        bg: isDark ? '#123330' : '#F0FDFA',
      },
      {
        label: 'Store Expenses',
        value: formatCurrency(cards.total_store_expenses || 0),
        sub: `${expSec.expense_count || 0} entries`,
        icon: 'wallet' as const,
        color: '#E11D48',
        bg: isDark ? '#3B1924' : '#FFF1F2',
      },
      {
        label: 'Employee Salary Paid',
        value: formatCurrency(cards.total_employee_salary_paid || 0),
        sub: `${empSec.total_employees || 0} active staff`,
        icon: 'employees' as const,
        color: '#D97706',
        bg: isDark ? '#3D2C10' : '#FFFBEB',
      },
      {
        label: 'Stock Valuation',
        value: formatCurrency(cards.total_stock_valuation || 0),
        sub: `Retail: ${formatCurrency(cards.total_retail_valuation || 0)}`,
        icon: 'inventory' as const,
        color: '#0284C7',
        bg: isDark ? '#112E42' : '#F0F9FF',
      },
      {
        label: 'Incoming Stock Value',
        value: formatCurrency(cards.total_incoming_stock_value || 0),
        sub: `${invSec.incoming_orders_count || 0} open POs`,
        icon: 'Truck' as const,
        color: '#EA580C',
        bg: isDark ? '#3B210E' : '#FFF7ED',
      },
    ],
    [cards, billsSec, custSec, suppSec, expSec, empSec, invSec, brandColors, isDark]
  );

  const rangeLabel =
    activeRange.startDate === activeRange.endDate
      ? activeRange.startDate
      : `${activeRange.startDate} to ${activeRange.endDate}`;

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <AppHeader
        title="Sales Reports"
        subtitle={rangeLabel}
        showBack
        rightAction={
          <View style={styles.headerActions}>
            <TouchableOpacity
              onPress={() =>
                navigation.navigate('DownloadReports', {
                  period,
                  startDate: activeRange.startDate,
                  endDate: activeRange.endDate,
                })
              }
              style={[styles.downloadPill, { backgroundColor: brandColors.primaryOrange }]}
            >
              <AppIcon name="FileText" size={14} color="#FFFFFF" />
              <Text style={styles.downloadPillText}>PDF</Text>
            </TouchableOpacity>
            <TouchableOpacity
              onPress={() => navigation.navigate('InventoryValuation')}
              style={[
                styles.valBadgeBtn,
                { backgroundColor: isDark ? colors.badgeOrangeBg : brandColors.lightOrange },
              ]}
            >
              <AppIcon name="pie" size={16} color={brandColors.primaryOrange} />
            </TouchableOpacity>
          </View>
        }
      />

      {loading && !report ? (
        <FullPageReportsSkeleton />
      ) : (
        <ScrollView
          showsVerticalScrollIndicator={false}
          contentContainerStyle={styles.scrollContent}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              colors={[brandColors.primaryOrange]}
            />
          }
        >
          {/* Period Filter Bar */}
          <View
            style={[
              styles.periodBar,
              { backgroundColor: colors.cardBg, borderColor: colors.cardBorder },
            ]}
          >
            {PERIOD_TABS.map((p) => {
              const active = period === p.key;
              return (
                <TouchableOpacity
                  key={p.key}
                  onPress={() => setPeriod(p.key)}
                  style={[
                    styles.periodPill,
                    active && { backgroundColor: brandColors.primaryOrange },
                  ]}
                  activeOpacity={0.85}
                >
                  <Text
                    style={[
                      styles.periodText,
                      { color: active ? '#FFFFFF' : colors.textSecondary },
                    ]}
                  >
                    {p.label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>

          {/* Visual Calendar Picker for Single Day or Custom Date Range */}
          {period === 'day' && (
            <AppCard style={styles.datePickerCard}>
              <CalendarDatePicker
                label="Select Date"
                value={singleDay}
                maxDate={todayYmd}
                onChange={(d) => d && setSingleDay(d)}
                compact
              />
            </AppCard>
          )}

          {period === 'custom' && (
            <AppCard style={styles.datePickerCard}>
              <View style={styles.customRangeRow}>
                <View style={{ flex: 1 }}>
                  <CalendarDatePicker
                    label="Start Date"
                    value={customStart}
                    maxDate={todayYmd}
                    onChange={(d) => {
                      if (!d) return;
                      setCustomStart(d);
                      if (customEnd < d) setCustomEnd(d);
                    }}
                    compact
                  />
                </View>
                <View style={{ flex: 1 }}>
                  <CalendarDatePicker
                    label="End Date"
                    value={customEnd}
                    minDate={customStart}
                    maxDate={todayYmd}
                    onChange={(d) => d && setCustomEnd(d)}
                    compact
                  />
                </View>
              </View>
            </AppCard>
          )}

          {/* Download Reports CTA Banner */}
          <TouchableOpacity
            activeOpacity={0.85}
            onPress={() =>
              navigation.navigate('DownloadReports', {
                period,
                startDate: activeRange.startDate,
                endDate: activeRange.endDate,
              })
            }
            style={[
              styles.pdfBanner,
              {
                backgroundColor: isDark ? '#2B1B0E' : '#FFF7ED',
                borderColor: brandColors.primaryOrange + '55',
              },
            ]}
          >
            <View style={[styles.pdfBannerIcon, { backgroundColor: brandColors.primaryOrange }]}>
              <AppIcon name="FileText" size={18} color="#FFFFFF" />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={[styles.pdfBannerTitle, { color: colors.textPrimary }]}>
                Download Reports (PDF)
              </Text>
              <Text style={[styles.pdfBannerSub, { color: colors.textSecondary }]}>
                Pick single/multiple days, choose sections & export formatted PDF
              </Text>
            </View>
            <AppIcon name="ChevronRight" size={18} color={brandColors.primaryOrange} />
          </TouchableOpacity>

          {/* 9 Summary KPI Cards (Overview Values & Counts Only) */}
          <View style={styles.gridWrap}>
            {summaryGrid.map((c) => (
              <AppCard key={c.label} style={styles.gridCard}>
                <View style={styles.gridCardTop}>
                  <View style={[styles.kpiIcon, { backgroundColor: c.bg }]}>
                    <AppIcon name={c.icon as any} size={16} color={c.color} />
                  </View>
                  <Text style={[styles.kpiLabel, { color: colors.textSecondary }]} numberOfLines={2}>
                    {c.label}
                  </Text>
                </View>
                <Text style={[styles.kpiValue, { color: c.color }]} numberOfLines={1}>
                  {c.value}
                </Text>
                <Text style={[styles.kpiSub, { color: colors.textMuted }]} numberOfLines={1}>
                  {c.sub}
                </Text>
              </AppCard>
            ))}
          </View>

          {/* Trend Chart */}
          {chartData.length > 0 && (
            <AppCard>
              <View style={styles.cardHeader}>
                <Text style={[styles.sectionTitle, { color: colors.textPrimary }]}>Sales Trend</Text>
                <AppIcon name="trending" size={18} color={brandColors.primaryOrange} />
              </View>
              <SalesBarChart data={chartData} barColor={brandColors.primaryOrange} />
            </AppCard>
          )}

          {/* 1. BILLS SECTION */}
          <SectionAccordion
            title="Bills"
            subtitle="Invoices & payment collections"
            expanded={expanded.bills}
            onToggle={() => toggleExpand('bills')}
            colors={colors}
            brandColors={brandColors}
            metrics={[
              { label: 'Bills', value: String(billsSec.bill_count || 0) },
              { label: 'Total', value: formatCurrency(billsSec.total_amount || 0) },
              { label: 'Paid', value: formatCurrency(billsSec.paid_amount || 0), color: '#16A34A' },
              { label: 'Pending', value: formatCurrency(billsSec.pending_amount || 0), color: '#E11D48' },
            ]}
          >
            {(billsSec.items || []).length === 0 ? (
              <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                No bills recorded in this date range.
              </Text>
            ) : (
              (billsSec.items || []).map((b: any) => (
                <View key={b.id} style={[styles.detailRow, { borderTopColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>
                      {b.bill_number} • {b.customer_name}
                    </Text>
                    <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                      {b.date} • {b.payment_method} • {String(b.payment_status || '').toUpperCase()}
                    </Text>
                  </View>
                  <View style={{ alignItems: 'flex-end' }}>
                    <Text style={[styles.rowAmt, { color: colors.textPrimary }]}>
                      {formatCurrency(b.total_amount)}
                    </Text>
                    {Number(b.pending_amount || 0) > 0 && (
                      <Text style={{ fontSize: 11, fontWeight: '700', color: '#E11D48' }}>
                        Due {formatCurrency(b.pending_amount)}
                      </Text>
                    )}
                  </View>
                </View>
              ))
            )}
          </SectionAccordion>

          {/* 2. CUSTOMERS SECTION */}
          <SectionAccordion
            title="Customers"
            subtitle="Registered customers & dues"
            expanded={expanded.customers}
            onToggle={() => toggleExpand('customers')}
            colors={colors}
            brandColors={brandColors}
            metrics={[
              { label: 'Total', value: String(custSec.total_customers || 0) },
              { label: 'Purchased', value: String(custSec.active_buyers_count || 0) },
              { label: 'Sales', value: formatCurrency(custSec.total_sales || 0) },
              { label: 'Pending', value: formatCurrency(custSec.pending_payments || 0), color: '#E11D48' },
            ]}
          >
            {(custSec.items || []).length === 0 ? (
              <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                No registered customer purchases in this period.
              </Text>
            ) : (
              (custSec.items || []).map((c: any) => (
                <View key={c.customer_id} style={[styles.detailRow, { borderTopColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>{c.name}</Text>
                    <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                      {c.customer_code} • {c.phone || 'No phone'} • {c.bill_count} bills
                    </Text>
                  </View>
                  <View style={{ alignItems: 'flex-end' }}>
                    <Text style={[styles.rowAmt, { color: colors.textPrimary }]}>
                      {formatCurrency(c.total_amount)}
                    </Text>
                    <Text
                      style={{
                        fontSize: 11,
                        fontWeight: '700',
                        color: Number(c.pending_amount || 0) > 0 ? '#E11D48' : '#16A34A',
                      }}
                    >
                      {Number(c.pending_amount || 0) > 0
                        ? `Due ${formatCurrency(c.pending_amount)}`
                        : 'Settled'}
                    </Text>
                  </View>
                </View>
              ))
            )}
          </SectionAccordion>

          {/* 3. SUPPLIERS SECTION */}
          <SectionAccordion
            title="Suppliers"
            subtitle="Purchases & supplier payments"
            expanded={expanded.suppliers}
            onToggle={() => toggleExpand('suppliers')}
            colors={colors}
            brandColors={brandColors}
            metrics={[
              { label: 'Suppliers', value: String(suppSec.total_suppliers || 0) },
              { label: 'Purchases', value: formatCurrency(suppSec.total_purchases || 0) },
              { label: 'Paid', value: formatCurrency(suppSec.payments_made || 0), color: '#16A34A' },
              { label: 'Pending', value: formatCurrency(suppSec.pending_payments || 0), color: '#E11D48' },
            ]}
          >
            {(suppSec.items || []).length === 0 ? (
              <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                No supplier purchases in this date range.
              </Text>
            ) : (
              (suppSec.items || []).map((s: any) => (
                <View key={s.supplier_id} style={[styles.detailRow, { borderTopColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>{s.name}</Text>
                    <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                      {s.supplier_code} • {s.order_count} orders
                    </Text>
                  </View>
                  <View style={{ alignItems: 'flex-end' }}>
                    <Text style={[styles.rowAmt, { color: colors.textPrimary }]}>
                      {formatCurrency(s.purchase_amount)}
                    </Text>
                    <Text
                      style={{
                        fontSize: 11,
                        fontWeight: '700',
                        color: Number(s.pending_amount || 0) > 0 ? '#E11D48' : '#16A34A',
                      }}
                    >
                      {Number(s.pending_amount || 0) > 0
                        ? `Pending ${formatCurrency(s.pending_amount)}`
                        : 'Paid'}
                    </Text>
                  </View>
                </View>
              ))
            )}
          </SectionAccordion>

          {/* 4. STORE EXPENSES SECTION */}
          <SectionAccordion
            title="Store Expenses"
            subtitle="Operating expenses in period"
            expanded={expanded.expenses}
            onToggle={() => toggleExpand('expenses')}
            colors={colors}
            brandColors={brandColors}
            metrics={[
              { label: 'Expense Count', value: String(expSec.expense_count || 0) },
              { label: 'Total Expenses', value: formatCurrency(expSec.total_expenses || 0), color: '#E11D48' },
            ]}
          >
            {(expSec.items || []).length === 0 ? (
              <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                No expenses recorded in this date range.
              </Text>
            ) : (
              (expSec.items || []).map((ex: any) => (
                <View key={ex.id} style={[styles.detailRow, { borderTopColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>
                      {ex.category} ({ex.expense_code})
                    </Text>
                    <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                      {ex.expense_date} • {ex.payment_method}
                      {ex.description ? ` • ${ex.description}` : ''}
                    </Text>
                  </View>
                  <Text style={[styles.rowAmt, { color: '#E11D48' }]}>
                    {formatCurrency(ex.amount)}
                  </Text>
                </View>
              ))
            )}
          </SectionAccordion>

          {/* 5. EMPLOYEES SECTION */}
          <SectionAccordion
            title="Employees"
            subtitle="Staff count & salary payments"
            expanded={expanded.employees}
            onToggle={() => toggleExpand('employees')}
            colors={colors}
            brandColors={brandColors}
            metrics={[
              { label: 'Staff', value: String(empSec.total_employees || 0) },
              { label: 'Salaries Paid', value: formatCurrency(empSec.salaries_paid || 0), color: '#16A34A' },
              { label: 'Pending', value: formatCurrency(empSec.pending_salaries || 0), color: '#D97706' },
            ]}
          >
            {(empSec.items || []).length === 0 ? (
              <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                No employee salary payments recorded for this period.
              </Text>
            ) : (
              (empSec.items || []).map((em: any) => (
                <View key={em.id} style={[styles.detailRow, { borderTopColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>
                      {em.name} ({em.role})
                    </Text>
                    <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                      Month {em.salary_month} • {em.status === 'paid' ? `Paid ${em.payment_date || ''}` : 'Unpaid'}
                    </Text>
                  </View>
                  <Text
                    style={[
                      styles.rowAmt,
                      { color: em.status === 'paid' ? '#16A34A' : '#D97706' },
                    ]}
                  >
                    {formatCurrency(em.net_salary)}
                  </Text>
                </View>
              ))
            )}
          </SectionAccordion>

          {/* 6. LOW STOCK & INVENTORY ALERT */}
          <SectionAccordion
            title="Low Stock & Inventory"
            subtitle="Products below threshold"
            expanded={expanded.low_stock}
            onToggle={() => toggleExpand('low_stock')}
            colors={colors}
            brandColors={brandColors}
            metrics={[
              {
                label: 'Low Stock',
                value: `${invSec.low_stock_count || 0} items`,
                color: Number(invSec.low_stock_count || 0) > 0 ? '#E11D48' : '#16A34A',
              },
              { label: 'Stock Value', value: formatCurrency(invSec.stock_valuation_cost || 0) },
              { label: 'Incoming PO', value: formatCurrency(invSec.incoming_stock_value || 0) },
            ]}
          >
            {(invSec.low_stock_products || []).length === 0 ? (
              <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                All active products are above their low-stock thresholds.
              </Text>
            ) : (
              (invSec.low_stock_products || []).map((p: any) => (
                <View key={p.id} style={[styles.detailRow, { borderTopColor: colors.borderLight }]}>
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.rowTitle, { color: colors.textPrimary }]}>{p.name}</Text>
                    <Text style={[styles.rowSub, { color: colors.textSecondary }]}>
                      ID: {p.product_code || p.id} • Threshold: {p.low_stock_qty} {p.unit}
                    </Text>
                  </View>
                  <View style={[styles.lowBadge, { backgroundColor: isDark ? '#3B191B' : '#FFEBEE' }]}>
                    <Text style={{ fontSize: 12, fontWeight: '800', color: '#E11D48' }}>
                      {p.available_stock} {p.unit}
                    </Text>
                  </View>
                </View>
              ))
            )}
          </SectionAccordion>
        </ScrollView>
      )}
    </View>
  );
};

interface SectionAccordionProps {
  title: string;
  subtitle: string;
  metrics: { label: string; value: string; color?: string }[];
  expanded: boolean;
  onToggle: () => void;
  colors: any;
  brandColors: any;
  children: React.ReactNode;
}

const SectionAccordion: React.FC<SectionAccordionProps> = ({
  title,
  subtitle,
  metrics,
  expanded,
  onToggle,
  colors,
  brandColors,
  children,
}) => (
  <AppCard style={styles.sectionCard}>
    <TouchableOpacity activeOpacity={0.8} onPress={onToggle} style={styles.accHeader}>
      <View style={{ flex: 1 }}>
        <Text style={[styles.accTitle, { color: colors.textPrimary }]}>{title}</Text>
        <Text style={[styles.accSub, { color: colors.textMuted }]}>{subtitle}</Text>
      </View>
      <View style={[styles.expandPill, { backgroundColor: brandColors.primaryOrange + '15' }]}>
        <Text style={{ fontSize: 11.5, fontWeight: '700', color: brandColors.primaryOrange }}>
          {expanded ? 'Hide Details' : 'View Details'}
        </Text>
        <AppIcon
          name={expanded ? 'ChevronDown' : 'ChevronRight'}
          size={14}
          color={brandColors.primaryOrange}
        />
      </View>
    </TouchableOpacity>

    <View style={[styles.metricsStrip, { borderTopColor: colors.borderLight }]}>
      {metrics.map((m) => (
        <View key={m.label} style={styles.metricCell}>
          <Text style={[styles.metricLabel, { color: colors.textMuted }]}>{m.label}</Text>
          <Text style={[styles.metricVal, { color: m.color || colors.textPrimary }]} numberOfLines={1}>
            {m.value}
          </Text>
        </View>
      ))}
    </View>

    {expanded && <View style={styles.accBody}>{children}</View>}
  </AppCard>
);

const styles = StyleSheet.create({
  container: { flex: 1 },
  headerActions: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  downloadPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 16,
  },
  downloadPillText: { color: '#FFFFFF', fontSize: 12, fontWeight: '800' },
  valBadgeBtn: {
    width: 34,
    height: 34,
    borderRadius: 17,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scrollContent: { padding: 14, paddingBottom: 36 },
  periodBar: {
    flexDirection: 'row',
    borderRadius: 14,
    borderWidth: 1,
    padding: 4,
    marginBottom: 12,
  },
  periodPill: {
    flex: 1,
    paddingVertical: 9,
    borderRadius: 10,
    alignItems: 'center',
  },
  periodText: { fontSize: 12.5, fontWeight: '800' },
  datePickerCard: { marginBottom: 12, paddingVertical: 10 },
  customRangeRow: { flexDirection: 'row', gap: 10 },
  pdfBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    borderRadius: 14,
    borderWidth: 1,
    padding: 12,
    marginBottom: 14,
  },
  pdfBannerIcon: {
    width: 38,
    height: 38,
    borderRadius: 11,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pdfBannerTitle: { fontSize: 14, fontWeight: '800' },
  pdfBannerSub: { fontSize: 11.5, marginTop: 2 },
  gridWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  gridCard: {
    width: '48.6%',
    marginBottom: 10,
    padding: 12,
  },
  gridCardTop: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 8,
  },
  kpiIcon: {
    width: 30,
    height: 30,
    borderRadius: 9,
    alignItems: 'center',
    justifyContent: 'center',
  },
  kpiLabel: { flex: 1, fontSize: 11.5, fontWeight: '700' },
  kpiValue: { fontSize: 17, fontWeight: '900', marginBottom: 2 },
  kpiSub: { fontSize: 11, fontWeight: '600' },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  sectionTitle: { fontSize: 15, fontWeight: '800' },
  sectionCard: { marginBottom: 12 },
  accHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 10,
  },
  accTitle: { fontSize: 15.5, fontWeight: '800' },
  accSub: { fontSize: 11.5, marginTop: 1 },
  expandPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 14,
  },
  metricsStrip: {
    flexDirection: 'row',
    borderTopWidth: 1,
    paddingTop: 10,
    gap: 6,
  },
  metricCell: { flex: 1 },
  metricLabel: { fontSize: 10.5, fontWeight: '700', textTransform: 'uppercase' },
  metricVal: { fontSize: 13.5, fontWeight: '800', marginTop: 2 },
  accBody: { marginTop: 10 },
  detailRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderTopWidth: 1,
    paddingVertical: 9,
    gap: 10,
  },
  rowTitle: { fontSize: 13, fontWeight: '700' },
  rowSub: { fontSize: 11.5, marginTop: 2 },
  rowAmt: { fontSize: 13.5, fontWeight: '800' },
  lowBadge: {
    paddingHorizontal: 9,
    paddingVertical: 4,
    borderRadius: 8,
  },
  emptyText: { fontSize: 12.5, paddingVertical: 8, fontStyle: 'italic' },
});

export default SalesReportsView;
