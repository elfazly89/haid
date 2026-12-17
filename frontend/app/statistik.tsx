import React, { useCallback, useState } from 'react';
import { View, Text, StyleSheet, ScrollView, RefreshControl, ActivityIndicator } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect } from 'expo-router';
import { format, parseISO } from 'date-fns';
import { id as localeId } from 'date-fns/locale';
import { api, tzOffsetMenit } from '../src/api';
import { colors } from '../src/theme';
import HeaderBack from '../src/HeaderBack';

type Stats = {
  history: {
    start: string;
    end: string;
    haid_days: number;
    cycle_days: number | null;
    source: 'log' | 'manual';
  }[];
  avg_haid_days: number | null;
  avg_cycle_days: number | null;
  avg_suci_days: number | null;
  cycle_count: number;
};

const MAKS_HAID_HARI = 15; // lebar penuh batang riwayat

const angka = (n: number | null) => (n === null ? '–' : n.toLocaleString('id-ID'));
const tanggal = (s: string) => format(parseISO(s), 'd MMM yyyy', { locale: localeId });

export default function StatistikScreen() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await api.get<Stats>('/stats', { params: { tz_offset_menit: tzOffsetMenit() } });
      setStats(res.data);
    } catch (e) {
      console.warn(e);
      setStats(null);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <HeaderBack title="Statistik Siklus" subtitle="Riwayat dan rata-rata haid" />
      {loading ? (
        <ActivityIndicator style={styles.loader} size="large" color={colors.primary} />
      ) : (
        <ScrollView
          contentContainerStyle={styles.scroll}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={colors.primary} />}
        >
          {!stats ? (
            <Text style={styles.kosong} testID="statistik-error">Gagal memuat. Tarik untuk mencoba lagi.</Text>
          ) : stats.cycle_count === 0 ? (
            <Text style={styles.kosong} testID="statistik-kosong">
              Belum ada riwayat haid. Catat darah untuk melihat statistik.
            </Text>
          ) : (
            <>
              <View style={styles.row}>
                <View style={styles.card} testID="statistik-lama-haid">
                  <Text style={styles.nilai}>{angka(stats.avg_haid_days)}</Text>
                  <Text style={styles.label}>Rata-rata lama haid (hari)</Text>
                </View>
                <View style={styles.card} testID="statistik-jarak-siklus">
                  <Text style={styles.nilai}>{angka(stats.avg_cycle_days)}</Text>
                  <Text style={styles.label}>Rata-rata jarak siklus (hari)</Text>
                </View>
              </View>
              <Text style={styles.suci}>Rata-rata masa suci: {angka(stats.avg_suci_days)} hari</Text>

              <Text style={styles.judul}>Riwayat</Text>
              {stats.history.map((h) => (
                <View key={h.start} style={styles.item} testID="statistik-riwayat">
                  <View style={styles.itemBaris}>
                    <Text style={styles.itemTanggal}>{tanggal(h.start)} – {tanggal(h.end)}</Text>
                    <Text style={styles.itemHari}>{angka(h.haid_days)} hari</Text>
                  </View>
                  <View style={styles.jalur}>
                    <View style={[styles.batang, { width: `${Math.min(h.haid_days / MAKS_HAID_HARI, 1) * 100}%` }]} />
                  </View>
                  <Text style={styles.itemInfo}>
                    {h.cycle_days !== null ? `Siklus ${h.cycle_days} hari` : ' '}
                    {h.source === 'manual' ? '  •  isian manual' : ''}
                  </Text>
                </View>
              ))}
              <Text style={styles.catatan}>Perkiraan saja, bukan penentu hukum.</Text>
            </>
          )}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  loader: { marginTop: 48 },
  scroll: { padding: 20 },
  kosong: { textAlign: 'center', color: colors.textSecondary, marginTop: 40, lineHeight: 20 },
  row: { flexDirection: 'row', gap: 12 },
  card: {
    flex: 1, backgroundColor: colors.surface, borderRadius: 16, padding: 16,
    alignItems: 'center', borderWidth: 1, borderColor: colors.border,
  },
  nilai: { fontSize: 26, fontWeight: '700', color: colors.primary },
  label: { fontSize: 11, color: colors.textSecondary, marginTop: 4, textAlign: 'center' },
  suci: { marginTop: 12, color: colors.text, textAlign: 'center' },
  judul: { fontSize: 16, fontWeight: '700', color: colors.text, marginTop: 24, marginBottom: 10 },
  item: {
    backgroundColor: colors.surface, borderRadius: 14, padding: 14, marginBottom: 10,
    borderWidth: 1, borderColor: colors.border,
  },
  itemBaris: { flexDirection: 'row', justifyContent: 'space-between', gap: 8 },
  itemTanggal: { flex: 1, color: colors.text, fontWeight: '600' },
  itemHari: { color: colors.textSecondary },
  jalur: { height: 8, borderRadius: 4, backgroundColor: colors.border, marginTop: 8 },
  batang: { height: 8, borderRadius: 4, backgroundColor: colors.status.HAID },
  itemInfo: { fontSize: 11, color: colors.textSecondary, marginTop: 6 },
  catatan: { fontSize: 12, color: colors.textSecondary, textAlign: 'center', marginTop: 8 },
});
