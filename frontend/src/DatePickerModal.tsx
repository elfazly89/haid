import React, { useState } from 'react';
import {
  Modal, View, Text, TouchableOpacity, StyleSheet, TouchableWithoutFeedback,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import {
  addMonths, subMonths, startOfMonth, endOfMonth, startOfWeek, endOfWeek,
  eachDayOfInterval, format, isSameMonth, isSameDay, parseISO, isValid,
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

export default function DatePickerModal({
  visible, initialDate, onClose, onSelect, maxDate, minDate, title = 'Pilih Tanggal',
}: Props) {
  const init = initialDate && isValid(parseISO(initialDate)) ? parseISO(initialDate) : new Date();
  const [viewMonth, setViewMonth] = useState<Date>(init);
  const [selected, setSelected] = useState<Date>(init);

  const monthStart = startOfMonth(viewMonth);
  const monthEnd = endOfMonth(viewMonth);
  const calStart = startOfWeek(monthStart, { weekStartsOn: 1 });
  const calEnd = endOfWeek(monthEnd, { weekStartsOn: 1 });
  const days = eachDayOfInterval({ start: calStart, end: calEnd });
  const weekDayLabels = ['Sn', 'Sl', 'Rb', 'Km', 'Jm', 'Sb', 'Ah'];

  // Year navigation
  const years = Array.from({ length: 80 }, (_, i) => new Date().getFullYear() - 70 + i);
  const [showYearList, setShowYearList] = useState(false);

  const handleConfirm = () => {
    onSelect(format(selected, 'yyyy-MM-dd'));
    onClose();
  };

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <TouchableWithoutFeedback onPress={onClose}>
        <View style={styles.backdrop}>
          <TouchableWithoutFeedback onPress={() => {}}>
            <View style={styles.modal} testID="date-picker-modal">
              {/* Header */}
              <View style={styles.header}>
                <Text style={styles.title}>{title}</Text>
                <TouchableOpacity onPress={onClose} testID="date-picker-close">
                  <Ionicons name="close" size={22} color={colors.textSecondary} />
                </TouchableOpacity>
              </View>

              {/* Year selector */}
              <TouchableOpacity
                style={styles.yearBar}
                onPress={() => setShowYearList(!showYearList)}
                testID="date-picker-year-toggle"
              >
                <Text style={styles.yearText}>{format(viewMonth, 'yyyy')}</Text>
                <Ionicons
                  name={showYearList ? 'chevron-up' : 'chevron-down'}
                  size={18}
                  color={colors.primary}
                />
              </TouchableOpacity>

              {showYearList ? (
                <View style={styles.yearGrid}>
                  {years.map((y) => (
                    <TouchableOpacity
                      key={y}
                      style={[
                        styles.yearCell,
                        viewMonth.getFullYear() === y && styles.yearCellActive,
                      ]}
                      onPress={() => {
                        const d = new Date(viewMonth);
                        d.setFullYear(y);
                        setViewMonth(d);
                        setShowYearList(false);
                      }}
                    >
                      <Text style={[
                        styles.yearCellText,
                        viewMonth.getFullYear() === y && styles.yearCellTextActive,
                      ]}>{y}</Text>
                    </TouchableOpacity>
                  ))}
                </View>
              ) : (
                <>
                  {/* Month navigator */}
                  <View style={styles.monthNav}>
                    <TouchableOpacity
                      onPress={() => setViewMonth(subMonths(viewMonth, 1))}
                      testID="date-picker-prev-month"
                    >
                      <Ionicons name="chevron-back" size={22} color={colors.primary} />
                    </TouchableOpacity>
                    <Text style={styles.monthLabel}>
                      {format(viewMonth, 'MMMM yyyy', { locale: localeId })}
                    </Text>
                    <TouchableOpacity
                      onPress={() => setViewMonth(addMonths(viewMonth, 1))}
                      testID="date-picker-next-month"
                    >
                      <Ionicons name="chevron-forward" size={22} color={colors.primary} />
                    </TouchableOpacity>
                  </View>

                  {/* Weekday header */}
                  <View style={styles.weekRow}>
                    {weekDayLabels.map((w) => (
                      <Text key={w} style={styles.weekLabel}>{w}</Text>
                    ))}
                  </View>

                  {/* Days grid */}
                  <View style={styles.grid}>
                    {days.map((day, idx) => {
                      const inMonth = isSameMonth(day, viewMonth);
                      const isSelected = isSameDay(day, selected);
                      const isToday = isSameDay(day, new Date());
                      const disabled =
                        (maxDate && day > maxDate) || (minDate && day < minDate);
                      return (
                        <TouchableOpacity
                          key={idx}
                          disabled={disabled}
                          onPress={() => setSelected(day)}
                          style={[
                            styles.dayCell,
                            isSelected && styles.daySelected,
                          ]}
                        >
                          <Text style={[
                            styles.dayNum,
                            !inMonth && styles.dayMuted,
                            disabled && styles.dayDisabled,
                            isToday && !isSelected && styles.dayToday,
                            isSelected && styles.daySelectedText,
                          ]}>
                            {format(day, 'd')}
                          </Text>
                        </TouchableOpacity>
                      );
                    })}
                  </View>
                </>
              )}

              {/* Footer buttons */}
              <View style={styles.footer}>
                <TouchableOpacity
                  style={styles.btnSecondary}
                  onPress={onClose}
                  testID="date-picker-cancel"
                >
                  <Text style={styles.btnSecondaryText}>Batal</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.btnPrimary}
                  onPress={handleConfirm}
                  testID="date-picker-confirm"
                >
                  <Text style={styles.btnPrimaryText}>Pilih</Text>
                </TouchableOpacity>
              </View>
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
    backgroundColor: 'rgba(45,38,51,0.5)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  modal: {
    backgroundColor: colors.surface,
    borderRadius: 24,
    padding: 18,
    width: '100%',
    maxWidth: 380,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  title: { fontSize: 16, fontWeight: '600', color: colors.text },
  yearBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 4,
    paddingVertical: 8,
  },
  yearText: { fontSize: 18, fontWeight: '600', color: colors.primary },
  yearGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    maxHeight: 260,
    paddingVertical: 8,
  },
  yearCell: {
    paddingHorizontal: 10, paddingVertical: 8,
    borderRadius: 12, backgroundColor: colors.background,
    minWidth: 60, alignItems: 'center',
  },
  yearCellActive: { backgroundColor: colors.primary },
  yearCellText: { fontSize: 13, color: colors.text },
  yearCellTextActive: { color: '#fff', fontWeight: '600' },

  monthNav: {
    flexDirection: 'row', alignItems: 'center',
    justifyContent: 'space-between', paddingVertical: 8,
  },
  monthLabel: { fontSize: 15, fontWeight: '600', color: colors.text },
  weekRow: { flexDirection: 'row', marginTop: 4 },
  weekLabel: {
    flex: 1, textAlign: 'center', fontSize: 11,
    color: colors.textSecondary, fontWeight: '600', paddingVertical: 6,
  },
  grid: { flexDirection: 'row', flexWrap: 'wrap' },
  dayCell: {
    width: '14.285%', aspectRatio: 1,
    alignItems: 'center', justifyContent: 'center',
    borderRadius: 12, marginVertical: 1,
  },
  daySelected: { backgroundColor: colors.primary },
  dayNum: { fontSize: 14, color: colors.text },
  dayMuted: { color: colors.textSecondary + '60' },
  dayDisabled: { color: colors.border },
  dayToday: { color: colors.primary, fontWeight: '700' },
  daySelectedText: { color: '#fff', fontWeight: '700' },

  footer: {
    flexDirection: 'row', gap: 10, marginTop: 14,
  },
  btnSecondary: {
    flex: 1, paddingVertical: 12, borderRadius: 24,
    borderWidth: 1, borderColor: colors.border, alignItems: 'center',
  },
  btnSecondaryText: { color: colors.textSecondary, fontSize: 14, fontWeight: '600' },
  btnPrimary: {
    flex: 1, paddingVertical: 12, borderRadius: 24,
    backgroundColor: colors.primary, alignItems: 'center',
  },
  btnPrimaryText: { color: '#fff', fontSize: 14, fontWeight: '600' },
});
