import React, { useCallback, useMemo, useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, ActivityIndicator } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { api } from '../../src/api';
import { colors, statusLabel } from '../../src/theme';
import {
  addMonths, subMonths, startOfMonth, endOfMonth, startOfWeek, endOfWeek,
  eachDayOfInterval, format, isSameMonth, isSameDay,
} from 'date-fns';
import { id as localeId } from 'date-fns/locale';
import HeaderBack from '../../src/HeaderBack';

const STATUS_COLOR: Record<string, string> = {
  HAID: colors.status.HAID,
  NIFAS: colors.status.NIFAS,
  ISTIHADHOH: colors.status.ISTIHADHOH,
  SUCI: colors.status.SUCI,
};

export default function KalenderScreen() {
  const [currentMonth, setCurrentMonth] = useState(new Date());
  const [periods, setPeriods] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState<Date | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/analyze');
      setPeriods(res.data.periods || []);
    } catch (e) {
      console.warn(e);
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  // Build classification map by yyyy-MM-dd
  const dayClassification = useMemo(() => {
    const m: Record<string, string> = {};
    for (const p of periods) {
      const start = new Date(p.start);
      const end = new Date(p.end);
      const days = eachDayOfInterval({ start, end });
      for (const d of days) {
        const key = format(d, 'yyyy-MM-dd');
        // Priority: HAID > NIFAS > ISTIHADHOH
        const existing = m[key];
        if (!existing) m[key] = p.classification;
        else if (p.classification === 'HAID') m[key] = 'HAID';
        else if (p.classification === 'NIFAS' && existing !== 'HAID') m[key] = 'NIFAS';
        else if (p.classification === 'ISTIHADHOH' && existing === 'SUCI') m[key] = 'ISTIHADHOH';
      }
    }
    return m;
  }, [periods]);

  const monthStart = startOfMonth(currentMonth);
  const monthEnd = endOfMonth(currentMonth);
  const calStart = startOfWeek(monthStart, { weekStartsOn: 1 });
  const calEnd = endOfWeek(monthEnd, { weekStartsOn: 1 });
  const days = eachDayOfInterval({ start: calStart, end: calEnd });

  const weekDayLabels = ['Sn', 'Sl', 'Rb', 'Km', 'Jm', 'Sb', 'Ah'];

  const selectedKey = selectedDate ? format(selectedDate, 'yyyy-MM-dd') : null;
  const selectedClassification = selectedKey ? dayClassification[selectedKey] : null;

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <HeaderBack title="Kalender Siklus" subtitle="Visualisasi status per hari" />
      <ScrollView contentContainerStyle={styles.scroll}>

        {/* Month navigator */}
        <View style={styles.monthNav}>
          <TouchableOpacity testID="prev-month" onPress={() => setCurrentMonth(subMonths(currentMonth, 1))}>
            <Ionicons name="chevron-back" size={24} color={colors.primary} />
          </TouchableOpacity>
          <Text style={styles.monthLabel}>
            {format(currentMonth, 'MMMM yyyy', { locale: localeId })}
          </Text>
          <TouchableOpacity testID="next-month" onPress={() => setCurrentMonth(addMonths(currentMonth, 1))}>
            <Ionicons name="chevron-forward" size={24} color={colors.primary} />
          </TouchableOpacity>
        </View>

        {loading ? (
          <ActivityIndicator color={colors.primary} style={{ marginTop: 24 }} />
        ) : (
          <View style={styles.calendarCard}>
            {/* Weekday header */}
            <View style={styles.weekRow}>
              {weekDayLabels.map((w) => (
                <Text key={w} style={styles.weekLabel}>{w}</Text>
              ))}
            </View>
            {/* Days grid */}
            <View style={styles.daysGrid}>
              {days.map((day, idx) => {
                const inMonth = isSameMonth(day, currentMonth);
                const key = format(day, 'yyyy-MM-dd');
                const classification = dayClassification[key];
                const isToday = isSameDay(day, new Date());
                const isSelected = selectedDate && isSameDay(day, selectedDate);
                const bgColor = classification ? STATUS_COLOR[classification] : undefined;

                return (
                  <TouchableOpacity
                    key={idx}
                    testID={`day-${key}`}
                    style={[
                      styles.dayCell,
                      bgColor && { backgroundColor: bgColor + (inMonth ? 'CC' : '40') },
                      isSelected && styles.daySelected,
                    ]}
                    onPress={() => setSelectedDate(day)}
                  >
                    <Text style={[
                      styles.dayNum,
                      !inMonth && { color: colors.textSecondary + '70' },
                      bgColor && { color: '#fff', fontWeight: '700' },
                      isToday && !bgColor && { color: colors.primary, fontWeight: '700' },
                    ]}>
                      {format(day, 'd')}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>
          </View>
        )}

        {/* Selected day info */}
        {selectedDate && (
          <View style={styles.selectedCard} testID="selected-day-card">
            <Text style={styles.selectedLabel}>
              {format(selectedDate, 'EEEE, d MMMM yyyy', { locale: localeId })}
            </Text>
            {selectedClassification ? (
              <View style={styles.selectedBadge}>
                <View style={[styles.statusDot, { backgroundColor: STATUS_COLOR[selectedClassification] }]} />
                <Text style={styles.selectedStatus}>{statusLabel[selectedClassification]}</Text>
              </View>
            ) : (
              <View style={styles.selectedBadge}>
                <View style={[styles.statusDot, { backgroundColor: STATUS_COLOR.SUCI }]} />
                <Text style={styles.selectedStatus}>Suci</Text>
              </View>
            )}
          </View>
        )}

        {/* Legend */}
        <View style={styles.legend}>
          <Text style={styles.legendTitle}>Keterangan Warna</Text>
          {(['HAID', 'NIFAS', 'ISTIHADHOH', 'SUCI'] as const).map((s) => (
            <View key={s} style={styles.legendItem}>
              <View style={[styles.legendDot, { backgroundColor: STATUS_COLOR[s] }]} />
              <Text style={styles.legendText}>{statusLabel[s]}</Text>
            </View>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  scroll: { padding: 20, paddingBottom: 40 },
  title: { fontSize: 26, fontWeight: '600', color: colors.text },
  subtitle: { fontSize: 13, color: colors.textSecondary, marginTop: 4, marginBottom: 16 },
  monthNav: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between',
    paddingVertical: 12, marginBottom: 8,
  },
  monthLabel: { fontSize: 18, fontWeight: '600', color: colors.text },
  calendarCard: {
    backgroundColor: colors.surface, borderRadius: 24, padding: 16,
    borderWidth: 1, borderColor: colors.border,
  },
  weekRow: { flexDirection: 'row', marginBottom: 8 },
  weekLabel: {
    flex: 1, textAlign: 'center', fontSize: 11,
    color: colors.textSecondary, fontWeight: '600',
  },
  daysGrid: { flexDirection: 'row', flexWrap: 'wrap' },
  dayCell: {
    width: '14.285%', aspectRatio: 1,
    alignItems: 'center', justifyContent: 'center',
    borderRadius: 14, marginVertical: 2,
  },
  daySelected: { borderWidth: 2, borderColor: colors.primary },
  dayNum: { fontSize: 14, color: colors.text },

  selectedCard: {
    backgroundColor: colors.surface, borderRadius: 18, padding: 16, marginTop: 16,
    borderWidth: 1, borderColor: colors.border,
  },
  selectedLabel: { fontSize: 13, color: colors.textSecondary },
  selectedBadge: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 6 },
  statusDot: { width: 10, height: 10, borderRadius: 5 },
  selectedStatus: { fontSize: 18, fontWeight: '700', color: colors.text },

  legend: { marginTop: 16, backgroundColor: colors.surface, padding: 16, borderRadius: 18, borderWidth: 1, borderColor: colors.border },
  legendTitle: { fontSize: 13, fontWeight: '600', color: colors.text, marginBottom: 10 },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: 10, marginVertical: 4 },
  legendDot: { width: 14, height: 14, borderRadius: 7 },
  legendText: { fontSize: 13, color: colors.text },
});
