import React, { useState, useEffect } from 'react';
import {
  Modal,
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  TouchableWithoutFeedback,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import {
  addMonths,
  subMonths,
  startOfMonth,
  endOfMonth,
  startOfWeek,
  endOfWeek,
  eachDayOfInterval,
  format,
  isSameMonth,
  isSameDay,
  parseISO,
  isValid,
} from 'date-fns';
import { id as localeId } from 'date-fns/locale';
import { colors } from './theme';

type Props = {
  visible: boolean;
  initialDate?: string; // YYYY-MM-DD
  onClose: () => void;
  onSelect: (date: string) => void; // YYYY-MM-DD
  maxDate?: Date;
  minDate?: Date;
  title?: string;
};

type ViewMode = 'days' | 'months' | 'years';

const MONTH_NAMES = [
  'Januari',
  'Februari',
  'Maret',
  'April',
  'Mei',
  'Juni',
  'Juli',
  'Agustus',
  'September',
  'Oktober',
  'November',
  'Desember',
];

const WEEKDAY_LABELS = ['Sn', 'Sl', 'Rb', 'Km', 'Jm', 'Sb', 'Ah'];

export default function DatePickerModal({
  visible,
  initialDate,
  onClose,
  onSelect,
  maxDate,
  minDate,
  title = 'Pilih Tanggal',
}: Props) {
  const getInitialDate = () => {
    if (initialDate && isValid(parseISO(initialDate))) {
      return parseISO(initialDate);
    }
    return new Date();
  };

  const [viewDate, setViewDate] = useState<Date>(getInitialDate());
  const [mode, setMode] = useState<ViewMode>('years');
  const [decadeStart, setDecadeStart] = useState<number>(
    Math.floor(getInitialDate().getFullYear() / 10) * 10
  );

  useEffect(() => {
    if (visible) {
      const init = getInitialDate();
      setViewDate(init);
      setDecadeStart(Math.floor(init.getFullYear() / 10) * 10);
      setMode('years');
    }
  }, [visible, initialDate]);

  // Safe year change
  const handleSelectYear = (year: number) => {
    const d = new Date(viewDate);
    const day = d.getDate();
    d.setDate(1);
    d.setFullYear(year);
    const maxDays = endOfMonth(d).getDate();
    d.setDate(Math.min(day, maxDays));
    setViewDate(d);
    // Automatic step transition: Year -> Month
    setMode('months');
  };

  // Safe month change
  const handleSelectMonth = (monthIndex: number) => {
    const d = new Date(viewDate);
    const day = d.getDate();
    d.setDate(1);
    d.setMonth(monthIndex);
    const maxDays = endOfMonth(d).getDate();
    d.setDate(Math.min(day, maxDays));
    setViewDate(d);
    // Automatic step transition: Month -> Days
    setMode('days');
  };

  // Single tap day select
  const handleSelectDay = (day: Date) => {
    const formatted = format(day, 'yyyy-MM-dd');
    onSelect(formatted);
    onClose();
  };

  const handleJumpToToday = () => {
    const today = new Date();
    if (maxDate && today > maxDate) return;
    if (minDate && today < minDate) return;
    setViewDate(today);
    setDecadeStart(Math.floor(today.getFullYear() / 10) * 10);
    setMode('days');
  };

  // Days grid calculation
  const monthStart = startOfMonth(viewDate);
  const monthEnd = endOfMonth(viewDate);
  const calStart = startOfWeek(monthStart, { weekStartsOn: 1 });
  const calEnd = endOfWeek(monthEnd, { weekStartsOn: 1 });
  const calDays = eachDayOfInterval({ start: calStart, end: calEnd });

  // Decade years (12 years in 4x3 grid: from decadeStart - 1 to decadeStart + 10)
  const decadeYears = Array.from({ length: 12 }, (_, i) => decadeStart - 1 + i);

  const selectedDateObj = initialDate && isValid(parseISO(initialDate)) ? parseISO(initialDate) : null;
  const previewFormatted = format(viewDate, 'EEEE, d MMMM yyyy', { locale: localeId });

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <TouchableWithoutFeedback onPress={onClose}>
        <View style={styles.backdrop}>
          <TouchableWithoutFeedback onPress={() => {}}>
            <View style={styles.modal} testID="date-picker-modal">
              {/* Header */}
              <View style={styles.header}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.title}>{title}</Text>
                  <Text style={styles.previewDate} numberOfLines={1}>
                    {previewFormatted}
                  </Text>
                </View>
                <TouchableOpacity
                  onPress={onClose}
                  style={styles.closeBtn}
                  testID="date-picker-close"
                  accessibilityLabel="Tutup"
                >
                  <Ionicons name="close" size={20} color={colors.textSecondary} />
                </TouchableOpacity>
              </View>

              {/* Navigation Bar / Mode Switchers (Tahun dahulu baru Bulan) */}
              <View style={styles.navBar}>
                {/* Year Pill */}
                <TouchableOpacity
                  style={[styles.pill, mode === 'years' && styles.pillActive]}
                  onPress={() => {
                    if (mode !== 'years') {
                      setDecadeStart(Math.floor(viewDate.getFullYear() / 10) * 10);
                      setMode('years');
                    } else {
                      setMode('days');
                    }
                  }}
                  testID="date-picker-year-toggle"
                  activeOpacity={0.7}
                >
                  <Text style={[styles.pillText, mode === 'years' && styles.pillTextActive]}>
                    {viewDate.getFullYear()}
                  </Text>
                  <Ionicons
                    name={mode === 'years' ? 'chevron-up' : 'chevron-down'}
                    size={14}
                    color={mode === 'years' ? '#fff' : colors.primary}
                  />
                </TouchableOpacity>

                {/* Month Pill */}
                <TouchableOpacity
                  style={[styles.pill, mode === 'months' && styles.pillActive]}
                  onPress={() => setMode(mode === 'months' ? 'days' : 'months')}
                  testID="date-picker-month-toggle"
                  activeOpacity={0.7}
                >
                  <Text style={[styles.pillText, mode === 'months' && styles.pillTextActive]}>
                    {MONTH_NAMES[viewDate.getMonth()]}
                  </Text>
                  <Ionicons
                    name={mode === 'months' ? 'chevron-up' : 'chevron-down'}
                    size={14}
                    color={mode === 'months' ? '#fff' : colors.primary}
                  />
                </TouchableOpacity>

                {/* Hari Ini Quick Button */}
                <TouchableOpacity
                  style={styles.todayButton}
                  onPress={handleJumpToToday}
                  testID="date-picker-today-btn"
                  activeOpacity={0.7}
                >
                  <Ionicons name="today-outline" size={14} color={colors.primary} />
                  <Text style={styles.todayText}>Hari Ini</Text>
                </TouchableOpacity>
              </View>

              {/* View 1: Decade Years Grid */}
              {mode === 'years' && (
                <View style={styles.viewContainer} testID="years-view">
                  <View style={styles.decadeNav}>
                    <TouchableOpacity
                      onPress={() => setDecadeStart(decadeStart - 10)}
                      style={styles.iconNavBtn}
                      testID="prev-decade-btn"
                    >
                      <Ionicons name="chevron-back" size={20} color={colors.primary} />
                    </TouchableOpacity>
                    <Text style={styles.decadeLabel}>
                      {decadeStart} – {decadeStart + 9}
                    </Text>
                    <TouchableOpacity
                      onPress={() => setDecadeStart(decadeStart + 10)}
                      style={styles.iconNavBtn}
                      testID="next-decade-btn"
                    >
                      <Ionicons name="chevron-forward" size={20} color={colors.primary} />
                    </TouchableOpacity>
                  </View>

                  <View style={styles.yearsGrid}>
                    {decadeYears.map((year) => {
                      const isCurrentYear = year === viewDate.getFullYear();
                      const isOutDecade = year < decadeStart || year > decadeStart + 9;
                      const disabled =
                        (maxDate && year > maxDate.getFullYear()) ||
                        (minDate && year < minDate.getFullYear());

                      return (
                        <TouchableOpacity
                          key={year}
                          disabled={disabled}
                          onPress={() => handleSelectYear(year)}
                          style={[
                            styles.yearChip,
                            isCurrentYear && styles.yearChipActive,
                            disabled && styles.chipDisabled,
                          ]}
                          testID={`year-chip-${year}`}
                        >
                          <Text
                            style={[
                              styles.yearChipText,
                              isOutDecade && styles.chipTextMuted,
                              isCurrentYear && styles.yearChipTextActive,
                              disabled && styles.chipTextDisabled,
                            ]}
                          >
                            {year}
                          </Text>
                        </TouchableOpacity>
                      );
                    })}
                  </View>
                </View>
              )}

              {/* View 2: Months Grid */}
              {mode === 'months' && (
                <View style={styles.viewContainer} testID="months-view">
                  <View style={styles.monthsGrid}>
                    {MONTH_NAMES.map((mName, idx) => {
                      const isCurrentMonth = idx === viewDate.getMonth();
                      const disabled =
                        (maxDate && new Date(viewDate.getFullYear(), idx, 1) > maxDate) ||
                        (minDate && endOfMonth(new Date(viewDate.getFullYear(), idx, 1)) < minDate);

                      return (
                        <TouchableOpacity
                          key={mName}
                          disabled={disabled}
                          onPress={() => handleSelectMonth(idx)}
                          style={[
                            styles.monthChip,
                            isCurrentMonth && styles.monthChipActive,
                            disabled && styles.chipDisabled,
                          ]}
                          testID={`month-chip-${idx}`}
                        >
                          <Text
                            style={[
                              styles.monthChipText,
                              isCurrentMonth && styles.monthChipTextActive,
                              disabled && styles.chipTextDisabled,
                            ]}
                          >
                            {mName}
                          </Text>
                        </TouchableOpacity>
                      );
                    })}
                  </View>
                </View>
              )}

              {/* View 3: Days Calendar View */}
              {mode === 'days' && (
                <View style={styles.viewContainer} testID="days-view">
                  {/* Month Quick Nav Arrows */}
                  <View style={styles.monthArrowsRow}>
                    <TouchableOpacity
                      onPress={() => setViewDate(subMonths(viewDate, 1))}
                      style={styles.iconNavBtn}
                      testID="date-picker-prev-month"
                    >
                      <Ionicons name="chevron-back" size={20} color={colors.primary} />
                    </TouchableOpacity>
                    <Text style={styles.monthDisplayLabel}>
                      {format(viewDate, 'MMMM yyyy', { locale: localeId })}
                    </Text>
                    <TouchableOpacity
                      onPress={() => setViewDate(addMonths(viewDate, 1))}
                      style={styles.iconNavBtn}
                      testID="date-picker-next-month"
                    >
                      <Ionicons name="chevron-forward" size={20} color={colors.primary} />
                    </TouchableOpacity>
                  </View>

                  {/* Weekday Header */}
                  <View style={styles.weekRow}>
                    {WEEKDAY_LABELS.map((w) => (
                      <Text key={w} style={styles.weekLabel}>
                        {w}
                      </Text>
                    ))}
                  </View>

                  {/* Days Grid */}
                  <View style={styles.daysGrid}>
                    {calDays.map((day, idx) => {
                      const inMonth = isSameMonth(day, viewDate);
                      const isSelected = selectedDateObj ? isSameDay(day, selectedDateObj) : false;
                      const isToday = isSameDay(day, new Date());
                      const disabled =
                        (maxDate && day > maxDate) || (minDate && day < minDate);

                      return (
                        <TouchableOpacity
                          key={idx}
                          disabled={disabled}
                          onPress={() => handleSelectDay(day)}
                          style={[
                            styles.dayCell,
                            isSelected && styles.daySelected,
                            isToday && !isSelected && styles.dayTodayCell,
                          ]}
                          testID={`day-${format(day, 'yyyy-MM-dd')}`}
                          activeOpacity={0.7}
                        >
                          <Text
                            style={[
                              styles.dayNum,
                              !inMonth && styles.dayMuted,
                              disabled && styles.dayDisabled,
                              isToday && !isSelected && styles.dayTodayText,
                              isSelected && styles.daySelectedText,
                            ]}
                          >
                            {format(day, 'd')}
                          </Text>
                        </TouchableOpacity>
                      );
                    })}
                  </View>

                  <Text style={styles.tapInstruction}>
                    *Ketuk tanggal yang diinginkan untuk langsung memilih
                  </Text>
                </View>
              )}
            </View>
          </TouchableWithoutFeedback>
        </View>
      </TouchableWithoutFeedback>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(30, 24, 38, 0.55)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 16,
  },
  modal: {
    backgroundColor: colors.surface,
    borderRadius: 24,
    padding: 18,
    width: '100%',
    maxWidth: 380,
    shadowColor: '#000',
    shadowOpacity: 0.2,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: 6 },
    elevation: 10,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    paddingBottom: 10,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  title: {
    fontSize: 14,
    fontWeight: '600',
    color: colors.textSecondary,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  previewDate: {
    fontSize: 17,
    fontWeight: '700',
    color: colors.primaryDark,
    marginTop: 2,
  },
  closeBtn: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
    marginLeft: 10,
  },
  navBar: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    gap: 8,
  },
  pill: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#F3EDF7',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
    gap: 4,
  },
  pillActive: {
    backgroundColor: colors.primary,
  },
  pillText: {
    fontSize: 13,
    fontWeight: '600',
    color: colors.primaryDark,
  },
  pillTextActive: {
    color: '#fff',
  },
  todayButton: {
    flexDirection: 'row',
    alignItems: 'center',
    marginLeft: 'auto',
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 16,
    backgroundColor: colors.background,
    borderWidth: 1,
    borderColor: colors.border,
    gap: 4,
  },
  todayText: {
    fontSize: 12,
    color: colors.primary,
    fontWeight: '600',
  },
  viewContainer: {
    minHeight: 280,
  },
  decadeNav: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 8,
    marginBottom: 6,
  },
  decadeLabel: {
    fontSize: 16,
    fontWeight: '700',
    color: colors.text,
  },
  iconNavBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
  },
  yearsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    justifyContent: 'space-between',
    paddingVertical: 4,
  },
  yearChip: {
    width: '31%',
    paddingVertical: 12,
    borderRadius: 14,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    borderColor: 'transparent',
  },
  yearChipActive: {
    backgroundColor: colors.primary,
    borderColor: colors.primaryDark,
  },
  yearChipText: {
    fontSize: 14,
    fontWeight: '600',
    color: colors.text,
  },
  yearChipTextActive: {
    color: '#fff',
    fontWeight: '700',
  },
  chipTextMuted: {
    color: colors.textSecondary + '70',
  },
  chipDisabled: {
    opacity: 0.35,
  },
  chipTextDisabled: {
    color: colors.border,
  },
  monthsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    justifyContent: 'space-between',
    paddingVertical: 10,
  },
  monthChip: {
    width: '31%',
    paddingVertical: 14,
    borderRadius: 14,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
  },
  monthChipActive: {
    backgroundColor: colors.primary,
  },
  monthChipText: {
    fontSize: 13,
    fontWeight: '600',
    color: colors.text,
  },
  monthChipTextActive: {
    color: '#fff',
    fontWeight: '700',
  },
  monthArrowsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 6,
    marginBottom: 4,
  },
  monthDisplayLabel: {
    fontSize: 15,
    fontWeight: '700',
    color: colors.text,
  },
  weekRow: {
    flexDirection: 'row',
    paddingVertical: 4,
  },
  weekLabel: {
    flex: 1,
    textAlign: 'center',
    fontSize: 11,
    fontWeight: '700',
    color: colors.textSecondary,
  },
  daysGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingVertical: 4,
  },
  dayCell: {
    width: '14.285%',
    aspectRatio: 1,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 12,
    marginVertical: 1,
  },
  daySelected: {
    backgroundColor: colors.primary,
  },
  dayTodayCell: {
    borderWidth: 1.5,
    borderColor: colors.primary,
  },
  dayNum: {
    fontSize: 14,
    fontWeight: '500',
    color: colors.text,
  },
  dayMuted: {
    color: colors.textSecondary + '50',
  },
  dayDisabled: {
    color: colors.border,
    opacity: 0.5,
  },
  dayTodayText: {
    color: colors.primary,
    fontWeight: '700',
  },
  daySelectedText: {
    color: '#fff',
    fontWeight: '700',
  },
  tapInstruction: {
    fontSize: 11,
    color: colors.textSecondary,
    textAlign: 'center',
    marginTop: 10,
    fontStyle: 'italic',
  },
});
