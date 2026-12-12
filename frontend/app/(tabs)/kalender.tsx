import React, { useCallback, useMemo, useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, ActivityIndicator } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { api, tzOffsetMenit } from '../../src/api';
import { DayStatus, FiqhDay, keteranganBersuci, petaHarian } from '../../src/fiqhTypes';
import { colors, statusLabel } from '../../src/theme';
import {
  addMonths, subMonths, startOfMonth, endOfMonth, startOfWeek, endOfWeek,
  eachDayOfInterval, format, isSameMonth, isSameDay,
} from 'date-fns';
import { id as localeId } from 'date-fns/locale';
import HeaderBack from '../../src/HeaderBack';

const STATUS_COLOR: Record<DayStatus, string> = colors.status;

export default function KalenderScreen() {
  const [currentMonth, setCurrentMonth] = useState(new Date());
  const [days, setDays] = useState<FiqhDay[]>([]);
  const [loading, setLoading] = useState(true);
  const [gagal, setGagal] = useState(false);
  const [selectedDate, setSelectedDate] = useState<Date | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/analyze', { params: { tz_offset_menit: tzOffsetMenit() } });
      setDays(res.data.days || []);
      setGagal(false);
    } catch (e) {
      console.warn(e);
      setGagal(true); // jangan tampilkan hukum tanpa data dari server
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  // Satu status per tanggal (yyyy-MM-dd), dihitung backend di zona waktu perangkat.
  const dayClassification = useMemo(() => petaHarian(days), [days]);
  const dayInfo = useMemo(() => Object.fromEntries(days.map((d) => [d.date, d])), [days]);

  const monthStart = startOfMonth(currentMonth);
  const monthEnd = endOfMonth(currentMonth);
  const calStart = startOfWeek(monthStart, { weekStartsOn: 1 });
  const calEnd = endOfWeek(monthEnd, { weekStartsOn: 1 });
  const calDays = eachDayOfInterval({ start: calStart, end: calEnd });

  const weekDayLabels = ['Sn', 'Sl', 'Rb', 'Km', 'Jm', 'Sb', 'Ah'];

  const selectedKey = selectedDate ? format(selectedDate, 'yyyy-MM-dd') : null;
  const selectedClassification = selectedKey ? dayClassification[selectedKey] : null;
  const selectedInfo: FiqhDay | null = selectedKey ? dayInfo[selectedKey] || null : null;
  const selectedFuture = selectedKey ? selectedKey > format(new Date(), 'yyyy-MM-dd') : false;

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
        ) : gagal ? (
          <View style={styles.errorCard} testID="kalender-error">
            <Ionicons name="cloud-offline-outline" size={28} color={colors.textSecondary} />
            <Text style={styles.errorText}>Status per hari belum bisa dimuat. Periksa koneksi lalu coba lagi.</Text>
            <TouchableOpacity testID="kalender-retry" style={styles.retryButton} onPress={load}>
              <Text style={styles.retryText}>Coba lagi</Text>
            </TouchableOpacity>
          </View>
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
              {calDays.map((day, idx) => {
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
        {selectedDate && !loading && !gagal && (
          <View style={styles.selectedCard} testID="selected-day-card">
            <Text style={styles.selectedLabel}>
              {format(selectedDate, 'EEEE, d MMMM yyyy', { locale: localeId })}
            </Text>
            {selectedClassification && selectedInfo ? (
              <>
                <View style={styles.selectedBadge}>
                  <View style={[styles.statusDot, { backgroundColor: STATUS_COLOR[selectedClassification] }]} />
                  <Text style={styles.selectedStatus}>{statusLabel[selectedClassification]}</Text>
                </View>
                <Text style={styles.selectedBersuci} testID="selected-day-bersuci">{keteranganBersuci(selectedInfo)}</Text>
              </>
            ) : selectedFuture ? (
              <Text style={styles.selectedBersuci} testID="selected-day-kosong">
                Tanggal ini belum terjadi, jadi belum ada hukumnya.
              </Text>
            ) : (
              <Text style={styles.selectedBersuci} testID="selected-day-kosong">
                Tidak ada darah tercatat pada tanggal ini.
              </Text>
            )}
          </View>
        )}

        {/* Legend */}
        <View style={styles.legend}>
          <Text style={styles.legendTitle}>Keterangan Warna</Text>
          {(['HAID', 'NIFAS', 'RAGU', 'ISTIHADHOH', 'SUCI'] as const).map((s) => (
            <View key={s} style={styles.legendItem}>
              <View style={[styles.legendDot, { backgroundColor: STATUS_COLOR[s] }]} />
              <Text style={styles.legendText}>
                {statusLabel[s]}{s === 'RAGU' ? ' (mungkin haid, mungkin suci: tetap shalat & puasa)' : ''}
              </Text>
            </View>
          ))}
          <Text style={styles.legendNote}>Tanggal tanpa warna: tidak ada darah tercatat atau belum terjadi.</Text>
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
  selectedBersuci: { fontSize: 13, color: colors.text, marginTop: 8, lineHeight: 19 },

  errorCard: {
    backgroundColor: colors.surface, borderRadius: 24, padding: 24, alignItems: 'center', gap: 12,
    borderWidth: 1, borderColor: colors.border,
  },
  errorText: { fontSize: 14, color: colors.text, textAlign: 'center', lineHeight: 20 },
  retryButton: { backgroundColor: colors.primary, paddingVertical: 10, paddingHorizontal: 24, borderRadius: 20 },
  retryText: { color: '#fff', fontSize: 14, fontWeight: '600' },

  legend: { marginTop: 16, backgroundColor: colors.surface, padding: 16, borderRadius: 18, borderWidth: 1, borderColor: colors.border },
  legendTitle: { fontSize: 13, fontWeight: '600', color: colors.text, marginBottom: 10 },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: 10, marginVertical: 4 },
  legendDot: { width: 14, height: 14, borderRadius: 7 },
  legendText: { fontSize: 13, color: colors.text, flex: 1 },
  legendNote: { fontSize: 11, color: colors.textSecondary, marginTop: 8, fontStyle: 'italic' },
});
