import React, { useState, useMemo, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Modal,
  SafeAreaView,
} from 'react-native';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';
import AppIcon from '../../stores/grocery/grocery_components/components/icons/AppIcon';

export interface CalendarDatePickerProps {
  label?: string;
  value?: string;
  onChange: (dateStr: string) => void;
  placeholder?: string;
  required?: boolean;
  mode?: 'date' | 'month';
  minDate?: string;
  maxDate?: string;
  compact?: boolean;
  allowClear?: boolean;
  disabled?: boolean;
  renderTrigger?: (opts: { onPress: () => void }) => React.ReactNode;
  externalVisible?: boolean;
  onExternalClose?: () => void;
}

const MONTH_NAMES = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];

const SHORT_MONTHS = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];

const WEEKDAYS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];

function parseInitialYearMonth(val?: string): { year: number; month: number } {
  const today = new Date();
  if (val && /^\d{4}-\d{2}/.test(val.trim())) {
    const parts = val.trim().slice(0, 7).split('-').map(Number);
    const y = parts[0];
    const m = parts[1];
    if (y >= 1970 && y <= 2100 && m >= 1 && m <= 12) {
      return { year: y, month: m - 1 };
    }
  }
  return { year: today.getFullYear(), month: today.getMonth() };
}

function pad2(n: number): string {
  return String(n).padStart(2, '0');
}

function toYmd(y: number, m0: number, d: number): string {
  return `${y}-${pad2(m0 + 1)}-${pad2(d)}`;
}

export const CalendarDatePicker: React.FC<CalendarDatePickerProps> = ({
  label,
  value,
  onChange,
  placeholder,
  required = false,
  mode = 'date',
  minDate,
  maxDate,
  compact = false,
  allowClear = false,
  disabled = false,
  renderTrigger,
  externalVisible,
  onExternalClose,
}) => {
  const { colors, brandColors, isDark } = useTheme();
  const [internalVisible, setInternalVisible] = useState(false);
  const visible = externalVisible !== undefined ? externalVisible : internalVisible;

  const openModal = () => setInternalVisible(true);
  const closeModal = () => {
    setInternalVisible(false);
    if (onExternalClose) onExternalClose();
  };

  const initial = useMemo(() => parseInitialYearMonth(value), [value]);
  const [viewYear, setViewYear] = useState(initial.year);
  const [viewMonth, setViewMonth] = useState(initial.month);
  const [draftValue, setDraftValue] = useState(value || '');

  useEffect(() => {
    if (visible) {
      const ym = parseInitialYearMonth(value);
      setViewYear(ym.year);
      setViewMonth(ym.month);
      setDraftValue(value || '');
    }
  }, [visible, value]);

  const todayObj = new Date();
  const todayYmd = toYmd(todayObj.getFullYear(), todayObj.getMonth(), todayObj.getDate());
  const todayYm = `${todayObj.getFullYear()}-${pad2(todayObj.getMonth() + 1)}`;

  const calendarCells = useMemo(() => {
    const firstWeekday = new Date(viewYear, viewMonth, 1).getDay();
    const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
    const cells: Array<{ day: number | null; ymd: string | null }> = [];
    for (let i = 0; i < firstWeekday; i++) {
      cells.push({ day: null, ymd: null });
    }
    for (let d = 1; d <= daysInMonth; d++) {
      cells.push({ day: d, ymd: toYmd(viewYear, viewMonth, d) });
    }
    while (cells.length % 7 !== 0) {
      cells.push({ day: null, ymd: null });
    }
    return cells;
  }, [viewYear, viewMonth]);

  const shiftMonth = (delta: number) => {
    const next = new Date(viewYear, viewMonth + delta, 1);
    setViewYear(next.getFullYear());
    setViewMonth(next.getMonth());
  };

  const isOutOfBounds = (ymd: string): boolean => {
    if (minDate && ymd < minDate.slice(0, 10)) return true;
    if (maxDate && ymd > maxDate.slice(0, 10)) return true;
    return false;
  };

  const displayPlaceholder = placeholder || (mode === 'month' ? 'Select Month' : 'Select Date');
  const displayValue = useMemo(() => {
    if (!value) return '';
    if (mode === 'month' && /^\d{4}-\d{2}/.test(value)) {
      const [y, m] = value.slice(0, 7).split('-').map(Number);
      return `${SHORT_MONTHS[(m || 1) - 1]} ${y}`;
    }
    return value.slice(0, 10);
  }, [value, mode]);

  const commit = (nextVal: string) => {
    onChange(nextVal);
    closeModal();
  };

  return (
    <View style={renderTrigger ? undefined : compact ? styles.compactContainer : styles.container}>
      {renderTrigger ? (
        <>{renderTrigger({ onPress: openModal })}</>
      ) : (
        <>
          {label ? (
            <Text style={[styles.label, { color: colors.textSecondary }]}>
              {label} {required ? <Text style={{ color: brandColors.error || '#DC2626' }}>*</Text> : null}
            </Text>
          ) : null}

          <TouchableOpacity
            activeOpacity={0.75}
            disabled={disabled}
            onPress={openModal}
            style={[
              compact ? styles.compactField : styles.field,
              {
                backgroundColor: isDark ? colors.surfaceSubtle || colors.surface : colors.surface,
                borderColor: colors.border,
                opacity: disabled ? 0.6 : 1,
              },
            ]}
          >
            <View style={styles.fieldLeft}>
              <AppIcon name="calendar" size={compact ? 15 : 17} color={brandColors.primaryOrange || '#FF6D00'} />
              <Text
                numberOfLines={1}
                style={[
                  compact ? styles.compactText : styles.fieldText,
                  { color: value ? colors.textPrimary : colors.textMuted },
                ]}
              >
                {displayValue || displayPlaceholder}
              </Text>
            </View>
            {allowClear && value ? (
              <TouchableOpacity
                hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
                onPress={() => onChange('')}
              >
                <AppIcon name="close" size={14} color={colors.textMuted} />
              </TouchableOpacity>
            ) : (
              <AppIcon name="ChevronDown" size={14} color={colors.textMuted} />
            )}
          </TouchableOpacity>
        </>
      )}

      <Modal visible={visible} transparent animationType="fade" onRequestClose={closeModal}>
        <SafeAreaView style={styles.overlay}>
          <View style={[styles.modalCard, { backgroundColor: colors.surface, borderColor: colors.border }]}>
            <View style={styles.modalHeader}>
              <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
                {label || (mode === 'month' ? 'Select Month' : 'Select Date')}
              </Text>
              <TouchableOpacity onPress={closeModal}>
                <AppIcon name="close" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>

            {mode === 'month' ? (
              <>
                <View style={styles.navBar}>
                  <TouchableOpacity
                    style={[styles.navArrow, { borderColor: colors.border }]}
                    onPress={() => setViewYear((y) => y - 1)}
                  >
                    <AppIcon name="ChevronLeft" size={18} color={colors.textPrimary} />
                  </TouchableOpacity>
                  <Text style={[styles.navTitle, { color: colors.textPrimary }]}>{viewYear}</Text>
                  <TouchableOpacity
                    style={[styles.navArrow, { borderColor: colors.border }]}
                    onPress={() => setViewYear((y) => y + 1)}
                  >
                    <AppIcon name="ChevronRight" size={18} color={colors.textPrimary} />
                  </TouchableOpacity>
                </View>

                <View style={styles.monthGrid}>
                  {SHORT_MONTHS.map((mName, idx) => {
                    const ym = `${viewYear}-${pad2(idx + 1)}`;
                    const isSelected = draftValue.slice(0, 7) === ym;
                    const isCur = todayYm === ym;
                    return (
                      <TouchableOpacity
                        key={ym}
                        onPress={() => commit(ym)}
                        style={[
                          styles.monthCell,
                          {
                            backgroundColor: isSelected
                              ? brandColors.primaryOrange || '#FF6D00'
                              : isCur
                              ? isDark
                                ? '#3D240E'
                                : '#FFF3E0'
                              : isDark
                              ? colors.background
                              : '#F8FAFC',
                            borderColor: isSelected || isCur ? brandColors.primaryOrange || '#FF6D00' : colors.border,
                          },
                        ]}
                      >
                        <Text
                          style={[
                            styles.monthCellText,
                            { color: isSelected ? '#FFFFFF' : colors.textPrimary },
                          ]}
                        >
                          {mName}
                        </Text>
                      </TouchableOpacity>
                    );
                  })}
                </View>

                <View style={styles.footerRow}>
                  <TouchableOpacity
                    style={[styles.quickBtn, { borderColor: colors.border }]}
                    onPress={() => commit(todayYm)}
                  >
                    <Text style={{ color: brandColors.primaryOrange || '#FF6D00', fontWeight: '700', fontSize: 13 }}>
                      This Month
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={[styles.quickBtn, { borderColor: colors.border }]}
                    onPress={closeModal}
                  >
                    <Text style={{ color: colors.textSecondary, fontWeight: '600', fontSize: 13 }}>Close</Text>
                  </TouchableOpacity>
                </View>
              </>
            ) : (
              <>
                {/* Year + Month Navigation */}
                <View style={styles.navBar}>
                  <View style={styles.navControls}>
                    <TouchableOpacity
                      style={[styles.navArrow, { borderColor: colors.border }]}
                      onPress={() => setViewYear((y) => y - 1)}
                    >
                      <Text style={{ color: colors.textPrimary, fontWeight: '800', fontSize: 12 }}>«</Text>
                    </TouchableOpacity>
                    <TouchableOpacity
                      style={[styles.navArrow, { borderColor: colors.border }]}
                      onPress={() => shiftMonth(-1)}
                    >
                      <AppIcon name="ChevronLeft" size={17} color={colors.textPrimary} />
                    </TouchableOpacity>
                  </View>

                  <Text style={[styles.navTitle, { color: colors.textPrimary }]}>
                    {MONTH_NAMES[viewMonth]} {viewYear}
                  </Text>

                  <View style={styles.navControls}>
                    <TouchableOpacity
                      style={[styles.navArrow, { borderColor: colors.border }]}
                      onPress={() => shiftMonth(1)}
                    >
                      <AppIcon name="ChevronRight" size={17} color={colors.textPrimary} />
                    </TouchableOpacity>
                    <TouchableOpacity
                      style={[styles.navArrow, { borderColor: colors.border }]}
                      onPress={() => setViewYear((y) => y + 1)}
                    >
                      <Text style={{ color: colors.textPrimary, fontWeight: '800', fontSize: 12 }}>»</Text>
                    </TouchableOpacity>
                  </View>
                </View>

                {/* Weekday Headers */}
                <View style={styles.weekRow}>
                  {WEEKDAYS.map((w) => (
                    <Text key={w} style={[styles.weekCell, { color: colors.textMuted }]}>
                      {w}
                    </Text>
                  ))}
                </View>

                {/* Calendar Days Grid */}
                <View style={styles.daysGrid}>
                  {calendarCells.map((cell, idx) => {
                    if (!cell.day || !cell.ymd) {
                      return <View key={`e-${idx}`} style={styles.daySlot} />;
                    }
                    const selected = draftValue.slice(0, 10) === cell.ymd;
                    const isToday = cell.ymd === todayYmd;
                    const blocked = isOutOfBounds(cell.ymd);
                    return (
                      <TouchableOpacity
                        key={cell.ymd}
                        disabled={blocked}
                        onPress={() => commit(cell.ymd!)}
                        style={[
                          styles.daySlot,
                          selected && {
                            backgroundColor: brandColors.primaryOrange || '#FF6D00',
                            borderRadius: 10,
                          },
                          !selected &&
                            isToday && {
                              borderWidth: 1.5,
                              borderColor: brandColors.primaryOrange || '#FF6D00',
                              borderRadius: 10,
                            },
                        ]}
                      >
                        <Text
                          style={[
                            styles.dayText,
                            {
                              color: blocked
                                ? colors.textMuted
                                : selected
                                ? '#FFFFFF'
                                : isToday
                                ? brandColors.primaryOrange || '#FF6D00'
                                : colors.textPrimary,
                              opacity: blocked ? 0.35 : 1,
                              fontWeight: selected || isToday ? '800' : '600',
                            },
                          ]}
                        >
                          {cell.day}
                        </Text>
                      </TouchableOpacity>
                    );
                  })}
                </View>

                <View style={styles.footerRow}>
                  <View style={{ flexDirection: 'row', gap: 8 }}>
                    <TouchableOpacity
                      style={[styles.quickBtn, { borderColor: colors.border }]}
                      onPress={() => commit(todayYmd)}
                    >
                      <Text style={{ color: brandColors.primaryOrange || '#FF6D00', fontWeight: '700', fontSize: 13 }}>
                        Today
                      </Text>
                    </TouchableOpacity>
                    {allowClear ? (
                      <TouchableOpacity
                        style={[styles.quickBtn, { borderColor: colors.border }]}
                        onPress={() => commit('')}
                      >
                        <Text style={{ color: colors.textSecondary, fontWeight: '600', fontSize: 13 }}>
                          Clear
                        </Text>
                      </TouchableOpacity>
                    ) : null}
                  </View>
                  <TouchableOpacity
                    style={[styles.quickBtn, { borderColor: colors.border }]}
                    onPress={closeModal}
                  >
                    <Text style={{ color: colors.textSecondary, fontWeight: '600', fontSize: 13 }}>Close</Text>
                  </TouchableOpacity>
                </View>
              </>
            )}
          </View>
        </SafeAreaView>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { marginBottom: 12 },
  compactContainer: { marginBottom: 0 },
  label: { fontSize: 13, fontWeight: '700', marginBottom: 6 },
  field: {
    height: 46,
    borderRadius: 12,
    borderWidth: 1,
    paddingHorizontal: 12,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  compactField: {
    height: 38,
    borderRadius: 10,
    borderWidth: 1,
    paddingHorizontal: 10,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  fieldLeft: { flexDirection: 'row', alignItems: 'center', gap: 8, flex: 1 },
  fieldText: { fontSize: 14, fontWeight: '600' },
  compactText: { fontSize: 12.5, fontWeight: '600' },
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 18,
  },
  modalCard: {
    width: '100%',
    maxWidth: 370,
    borderRadius: 20,
    borderWidth: 1,
    padding: 18,
    elevation: 8,
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  modalTitle: { fontSize: 16, fontWeight: '800' },
  navBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  navControls: { flexDirection: 'row', gap: 6 },
  navArrow: {
    width: 32,
    height: 32,
    borderRadius: 8,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  navTitle: { fontSize: 15, fontWeight: '800' },
  weekRow: { flexDirection: 'row', marginBottom: 6 },
  weekCell: {
    width: '14.2857%',
    textAlign: 'center',
    fontSize: 11.5,
    fontWeight: '700',
  },
  daysGrid: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 12 },
  daySlot: {
    width: '14.2857%',
    height: 38,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dayText: { fontSize: 13.5 },
  monthGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginBottom: 14,
  },
  monthCell: {
    width: '23%',
    paddingVertical: 11,
    borderRadius: 10,
    borderWidth: 1,
    alignItems: 'center',
  },
  monthCellText: { fontSize: 13, fontWeight: '700' },
  footerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingTop: 8,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: '#CBD5E1',
  },
  quickBtn: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 9,
    borderWidth: 1,
  },
});

export default CalendarDatePicker;
