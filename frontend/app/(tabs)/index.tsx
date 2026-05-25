import React, { useCallback, useState } from 'react';
import {
  View, Text, StyleSheet, ScrollView, RefreshControl, ActivityIndicator,
  TouchableOpacity,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { colors, statusLabel } from '../../src/theme';
import { format } from 'date-fns';
import { id as localeId } from 'date-fns/locale';

type Analysis = {
  current_status: string;
  ibadah: { shalat: string; puasa: string };
  instruksi: string;
  next_haid_estimate: string | null;
  stats: { avg_haid_days: number; total_cycles: number };
  periods: any[];
};

export default function BerandaScreen() {
  const { user } = useAuth();
  const router = useRouter();
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await api.get<Analysis>('/analyze');
      setAnalysis(res.data);
    } catch (e) {
      console.warn(e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const onRefresh = () => {
    setRefreshing(true);
    load();
  };

  if (loading) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.centerLoader}>
          <ActivityIndicator size="large" color={colors.primary} />
        </View>
      </SafeAreaView>
    );
  }

  const status = analysis?.current_status || 'SUCI';
  const statusColor = colors.status[status as keyof typeof colors.status];
  const today = format(new Date(), "EEEE, d MMMM yyyy", { locale: localeId });

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.primary} />}
        testID="beranda-scroll"
      >
        {/* Greeting */}
        <View style={styles.header}>
          <Text style={styles.greeting}>Assalamu'alaikum 🌸</Text>
          <Text style={styles.userName}>{user?.full_name}</Text>
          <Text style={styles.date}>{today}</Text>
        </View>

        {/* Status Card - large */}
        <View testID="status-card" style={[styles.statusCard, { backgroundColor: statusColor }]}>
          <Text style={styles.statusLabel}>Status Hari Ini</Text>
          <Text testID="current-status-text" style={styles.statusText}>
            {statusLabel[status]}
          </Text>
          <View style={styles.statusDivider} />
          <Text style={styles.statusInstruksi}>{analysis?.instruksi}</Text>
        </View>

        {/* Ibadah Row */}
        <View style={styles.ibadahRow}>
          <View style={styles.ibadahCard} testID="ibadah-shalat-card">
            <Ionicons name="moon" size={22} color={colors.primaryDark} />
            <Text style={styles.ibadahCardLabel}>Shalat</Text>
            <Text style={[
              styles.ibadahCardStatus,
              { color: analysis?.ibadah.shalat === 'haram' ? colors.danger : colors.status.SUCI }
            ]}>
              {analysis?.ibadah.shalat === 'haram' ? 'Haram' : 'Wajib'}
            </Text>
          </View>
          <View style={styles.ibadahCard} testID="ibadah-puasa-card">
            <Ionicons name="sunny" size={22} color={colors.primaryDark} />
            <Text style={styles.ibadahCardLabel}>Puasa</Text>
            <Text style={[
              styles.ibadahCardStatus,
              { color: analysis?.ibadah.puasa === 'haram' ? colors.danger : colors.status.SUCI }
            ]}>
              {analysis?.ibadah.puasa === 'haram' ? 'Haram' : 'Wajib'}
            </Text>
          </View>
        </View>

        {/* Next haid estimate */}
        {analysis?.next_haid_estimate && (
          <View style={styles.infoBanner} testID="next-haid-banner">
            <Ionicons name="alarm" size={20} color={colors.primaryDark} />
            <View style={{ flex: 1, marginLeft: 12 }}>
              <Text style={styles.bannerTitle}>Estimasi Haid Berikutnya</Text>
              <Text style={styles.bannerText}>
                Sekitar {format(new Date(analysis.next_haid_estimate), 'd MMMM yyyy', { locale: localeId })}
              </Text>
            </View>
          </View>
        )}

        {/* Reminder shalat banner if SUCI */}
        {status === 'SUCI' && (
          <View style={[styles.infoBanner, { backgroundColor: '#E8F0EC' }]} testID="reminder-shalat-banner">
            <Ionicons name="checkmark-circle" size={20} color={colors.status.SUCI} />
            <View style={{ flex: 1, marginLeft: 12 }}>
              <Text style={styles.bannerTitle}>Jangan lupa shalat 5 waktu</Text>
              <Text style={styles.bannerText}>Anda dalam keadaan suci, tunaikan shalat tepat waktu.</Text>
            </View>
          </View>
        )}

        {/* Stats */}
        <View style={styles.statsRow}>
          <View style={styles.statCard} testID="stat-avg-haid">
            <Text style={styles.statValue}>{analysis?.stats.avg_haid_days || 0}</Text>
            <Text style={styles.statLabel}>Rata-rata haid (hari)</Text>
          </View>
          <View style={styles.statCard} testID="stat-total-cycles">
            <Text style={styles.statValue}>{analysis?.stats.total_cycles || 0}</Text>
            <Text style={styles.statLabel}>Total siklus tercatat</Text>
          </View>
        </View>

        {/* Quick action */}
        <TouchableOpacity
          testID="quick-add-button"
          style={styles.quickAdd}
          onPress={() => router.push('/(tabs)/catat')}
        >
          <Ionicons name="add-circle" size={24} color="#fff" />
          <Text style={styles.quickAddText}>Catat Darah Baru</Text>
        </TouchableOpacity>

        <Text style={styles.disclaimer}>
          *Aplikasi ini berbasis kaidah Madzhab Syafi'i sebagai panduan. Untuk kasus rumit, konsultasikan dengan ustadzah/ahli fikih.
        </Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  centerLoader: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  scroll: { padding: 20, paddingBottom: 40 },
  header: { marginBottom: 20 },
  greeting: { fontSize: 14, color: colors.textSecondary },
  userName: { fontSize: 22, fontWeight: '600', color: colors.text, marginTop: 4 },
  date: { fontSize: 13, color: colors.textSecondary, marginTop: 2 },

  statusCard: {
    borderRadius: 24, padding: 24, marginBottom: 16,
    shadowColor: colors.shadow, shadowOpacity: 1, shadowRadius: 24,
    shadowOffset: { width: 0, height: 12 }, elevation: 5,
  },
  statusLabel: { color: 'rgba(255,255,255,0.85)', fontSize: 13, letterSpacing: 1, textTransform: 'uppercase' },
  statusText: { color: '#fff', fontSize: 38, fontWeight: '700', marginTop: 8, letterSpacing: -1 },
  statusDivider: { height: 1, backgroundColor: 'rgba(255,255,255,0.3)', marginVertical: 14 },
  statusInstruksi: { color: '#fff', fontSize: 14, lineHeight: 21, opacity: 0.95 },

  ibadahRow: { flexDirection: 'row', gap: 12, marginBottom: 16 },
  ibadahCard: {
    flex: 1, backgroundColor: colors.surface, borderRadius: 20,
    padding: 18, alignItems: 'center', borderWidth: 1, borderColor: colors.border,
  },
  ibadahCardLabel: { fontSize: 12, color: colors.textSecondary, marginTop: 8 },
  ibadahCardStatus: { fontSize: 18, fontWeight: '700', marginTop: 4 },

  infoBanner: {
    flexDirection: 'row', alignItems: 'center',
    backgroundColor: colors.primaryLight + '60',
    borderRadius: 16, padding: 16, marginBottom: 12,
  },
  bannerTitle: { fontSize: 13, fontWeight: '600', color: colors.text },
  bannerText: { fontSize: 12, color: colors.textSecondary, marginTop: 2 },

  statsRow: { flexDirection: 'row', gap: 12, marginTop: 6, marginBottom: 16 },
  statCard: {
    flex: 1, backgroundColor: colors.surface, borderRadius: 18, padding: 16,
    borderWidth: 1, borderColor: colors.border, alignItems: 'center',
  },
  statValue: { fontSize: 26, fontWeight: '700', color: colors.primary },
  statLabel: { fontSize: 11, color: colors.textSecondary, marginTop: 4, textAlign: 'center' },

  quickAdd: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center',
    backgroundColor: colors.primary, paddingVertical: 16, borderRadius: 28,
    gap: 10, marginTop: 8,
  },
  quickAddText: { color: '#fff', fontSize: 16, fontWeight: '600' },

  disclaimer: {
    marginTop: 24, fontSize: 11, color: colors.textSecondary,
    textAlign: 'center', fontStyle: 'italic', lineHeight: 16,
  },
});
