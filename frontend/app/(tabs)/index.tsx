import React, { useCallback, useState } from 'react';
import {
  View, Text, StyleSheet, ScrollView, RefreshControl, ActivityIndicator,
  TouchableOpacity,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { api, tzOffsetMenit } from '../../src/api';
import { useAuth } from '../../src/auth';
import { colors, statusLabel } from '../../src/theme';
import { format } from 'date-fns';
import { id as localeId } from 'date-fns/locale';
import DrawerMenu from '../../src/DrawerMenu';
import { FiqhDay, MENUNGGU_USTADZAH } from '../../src/fiqhTypes';

type Analysis = {
  current_status: string;
  ibadah: { shalat: string; puasa: string };
  instruksi: string;
  next_haid_estimate: string | null;
  stats: { avg_haid_days: number; total_cycles: number };
  periods: any[];
  days: FiqhDay[];
  data_kurang?: string[];
};

export default function BerandaScreen() {
  const { user } = useAuth();
  const router = useRouter();
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [drawerVisible, setDrawerVisible] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await api.get<Analysis>('/analyze', { params: { tz_offset_menit: tzOffsetMenit() } });
      setAnalysis(res.data);
    } catch (e) {
      console.warn(e);
      setAnalysis(null); // hasil lama tidak boleh tampil sebagai status hari ini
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

  const today = format(new Date(), "EEEE, d MMMM yyyy", { locale: localeId });
  const hariIni = analysis?.days?.find((d) => d.date === format(new Date(), 'yyyy-MM-dd'));

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      {/* Top Bar with Drawer Hamburger */}
      <View style={styles.topBar}>
        <TouchableOpacity
          testID="dashboard-hamburger-button"
          style={styles.hamburgerButton}
          onPress={() => setDrawerVisible(true)}
          accessibilityLabel="Buka Menu"
        >
          <Ionicons name="menu" size={26} color={colors.text} />
        </TouchableOpacity>
        <View style={styles.topBarTitleContainer}>
          <Text style={styles.topBarAppTitle}>Muslimah Cycle</Text>
          <Text style={styles.topBarSubTitle}>Madzhab Syafi'i</Text>
        </View>
        <TouchableOpacity
          testID="dashboard-quick-hijri-btn"
          style={styles.quickHijriButton}
          onPress={() => router.push('/cek-usia' as any)}
          accessibilityLabel="Kalkulator Usia Hijriyah"
        >
          <Ionicons name="moon" size={20} color={colors.primary} />
        </TouchableOpacity>
      </View>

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

        {/* Tanpa hasil terbaru dari server, layar tidak menebak hukum (mis. Suci/Wajib). */}
        {analysis ? (<>
        {/* Status Card - large */}
        <View testID="status-card" style={[styles.statusCard, { backgroundColor: colors.status[analysis.current_status as keyof typeof colors.status] }]}>
          <Text style={styles.statusLabel}>Status Hari Ini</Text>
          <Text testID="current-status-text" style={styles.statusText}>
            {statusLabel[analysis.current_status]}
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

        {/* Catatan lama yang tidak dihentikan ikut dihitung sampai catatan berikutnya */}
        {analysis.data_kurang?.includes('catatan_tidak_ditutup') && (
          <View style={[styles.infoBanner, { backgroundColor: colors.danger + '20' }]} testID="catatan-tidak-ditutup-banner">
            <Ionicons name="alert-circle" size={20} color={colors.danger} />
            <View style={{ flex: 1, marginLeft: 12 }}>
              <Text style={styles.bannerTitle}>Ada catatan darah yang belum dihentikan</Text>
              <Text style={styles.bannerText}>
                Catatan lama yang belum dihentikan dihitung terus keluar sampai catatan berikutnya. Isi waktu
                darah berhenti agar hukumnya tepat.
              </Text>
            </View>
          </View>
        )}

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

        {/* Hukum tanggal hari ini dari backend: judul dan isi dari entri hari yang sama */}
        {hariIni && (hariIni.status === 'RAGU' || hariIni.bersuci === 'mandi') && (
          <View style={[styles.infoBanner, { backgroundColor: colors.status[hariIni.status] + '30' }]} testID="hari-ini-banner">
            <Ionicons name={hariIni.status === 'RAGU' ? 'help-circle' : 'water'} size={20} color={colors.primaryDark} />
            <View style={{ flex: 1, marginLeft: 12 }}>
              <Text style={styles.bannerTitle}>Tanggal hari ini: {statusLabel[hariIni.status]}</Text>
              <Text style={styles.bannerText}>{hariIni.keterangan}</Text>
            </View>
          </View>
        )}

        {/* Reminder shalat banner if SUCI: isi dari backend (mis. pengingat mandi wajib sesudah haid) */}
        {analysis.current_status === 'SUCI' && (
          <View style={[styles.infoBanner, { backgroundColor: '#E8F0EC' }]} testID="reminder-shalat-banner">
            <Ionicons name="checkmark-circle" size={20} color={colors.status.SUCI} />
            <View style={{ flex: 1, marginLeft: 12 }}>
              <Text style={styles.bannerTitle}>Jangan lupa shalat 5 waktu</Text>
              <Text style={styles.bannerText}>{analysis.instruksi}</Text>
            </View>
          </View>
        )}

        {/* Stats */}
        <TouchableOpacity
          style={styles.statsRow}
          testID="stats-open-button"
          onPress={() => router.push('/statistik' as any)}
          accessibilityLabel="Buka Statistik Siklus"
        >
          <View style={styles.statCard} testID="stat-avg-haid">
            {/* Tanpa haid terlihat, backend mengirim angka cadangan; tampil seperti layar Statistik */}
            <Text style={styles.statValue}>
              {analysis.stats.total_cycles ? analysis.stats.avg_haid_days.toLocaleString('id-ID') : '–'}
            </Text>
            <Text style={styles.statLabel}>Rata-rata haid (hari)</Text>
          </View>
          <View style={styles.statCard} testID="stat-total-cycles">
            <Text style={styles.statValue}>{analysis?.stats.total_cycles || 0}</Text>
            <Text style={styles.statLabel}>Total siklus tercatat</Text>
          </View>
        </TouchableOpacity>

        </>) : (
          <View style={styles.errorCard} testID="beranda-error">
            <Ionicons name="cloud-offline-outline" size={40} color={colors.textSecondary} />
            <Text style={styles.errorTitle}>Status belum bisa dimuat</Text>
            <Text style={styles.errorText}>Periksa koneksi internet lalu coba lagi.</Text>
            <TouchableOpacity testID="beranda-retry" style={styles.retryButton} onPress={() => { setLoading(true); load(); }}>
              <Text style={styles.retryText}>Coba lagi</Text>
            </TouchableOpacity>
          </View>
        )}

        {/* Cek Usia Hijriyah Action Card (New Feature!) */}
        <TouchableOpacity
          testID="cek-usia-home-button"
          style={styles.hijriCard}
          onPress={() => router.push('/cek-usia' as any)}
          activeOpacity={0.8}
        >
          <View style={styles.hijriIconCircle}>
            <Ionicons name="moon" size={24} color="#7B4D94" />
          </View>
          <View style={{ flex: 1, marginLeft: 12 }}>
            <View style={{ flexDirection: 'row', alignItems: 'center' }}>
              <Text style={styles.hijriTitle}>Cek Usia Hijriyah</Text>
              <View style={styles.newBadge}>
                <Text style={styles.newBadgeText}>BARU</Text>
              </View>
            </View>
            <Text style={styles.hijriDesc}>
              Konversi tanggal lahir ke Hijriyah & validasi usia minimal haid (genap 9 th Hijriyah dikurangi 15 hr).{MENUNGGU_USTADZAH}
            </Text>
          </View>
          <Ionicons name="chevron-forward" size={20} color="#7B4D94" />
        </TouchableOpacity>

        {/* Simulation Action Card */}
        <TouchableOpacity
          testID="simulasi-home-button"
          style={styles.simulasiCard}
          onPress={() => router.push('/simulasi')}
          activeOpacity={0.8}
        >
          <View style={styles.simulasiIconCircle}>
            <Ionicons name="calculator-outline" size={24} color={colors.primary} />
          </View>
          <View style={{ flex: 1, marginLeft: 12 }}>
            <Text style={styles.simulasiTitle}>Simulasi Kasus Fikih</Text>
            <Text style={styles.simulasiDesc}>
              Uji kasus haid, suci, atau istihadhoh dengan kalender geser interaktif.
            </Text>
          </View>
          <Ionicons name="chevron-forward" size={20} color={colors.primary} />
        </TouchableOpacity>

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

      {/* Drawer Menu Component */}
      <DrawerMenu visible={drawerVisible} onClose={() => setDrawerVisible(false)} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  centerLoader: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  errorCard: {
    backgroundColor: colors.surface, borderRadius: 24, padding: 24, marginBottom: 16,
    alignItems: 'center', borderWidth: 1, borderColor: colors.border,
  },
  errorTitle: { fontSize: 18, fontWeight: '600', color: colors.text, marginTop: 12 },
  errorText: { fontSize: 14, color: colors.textSecondary, marginTop: 6, textAlign: 'center' },
  retryButton: { backgroundColor: colors.primary, paddingVertical: 12, paddingHorizontal: 28, borderRadius: 24, marginTop: 16 },
  retryText: { color: '#fff', fontSize: 15, fontWeight: '600' },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 10,
    backgroundColor: colors.surface,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  hamburgerButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
  },
  topBarTitleContainer: {
    alignItems: 'center',
  },
  topBarAppTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: colors.primaryDark,
    letterSpacing: 0.5,
  },
  topBarSubTitle: {
    fontSize: 10,
    color: colors.textSecondary,
    fontWeight: '500',
  },
  quickHijriButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: '#F3EDF7',
    alignItems: 'center',
    justifyContent: 'center',
  },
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

  simulasiCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderRadius: 20,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1.5,
    borderColor: colors.primaryLight,
    shadowColor: colors.shadow,
    shadowOpacity: 0.8,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 3,
  },
  hijriCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FAF5FC',
    borderRadius: 20,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1.5,
    borderColor: '#E8D5F0',
    shadowColor: colors.shadow,
    shadowOpacity: 0.8,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 3,
  },
  hijriIconCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#EFE2F5',
    alignItems: 'center',
    justifyContent: 'center',
  },
  hijriTitle: {
    fontSize: 14,
    fontWeight: '700',
    color: '#5C2D74',
  },
  hijriDesc: {
    fontSize: 12,
    color: colors.textSecondary,
    marginTop: 2,
    lineHeight: 16,
  },
  newBadge: {
    backgroundColor: '#9B51E0',
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 6,
    marginLeft: 6,
  },
  newBadgeText: {
    fontSize: 9,
    fontWeight: '700',
    color: '#fff',
  },
  simulasiIconCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.primaryLight + '50',
    alignItems: 'center',
    justifyContent: 'center',
  },
  simulasiTitle: {
    fontSize: 14,
    fontWeight: '700',
    color: colors.text,
  },
  simulasiDesc: {
    fontSize: 12,
    color: colors.textSecondary,
    marginTop: 2,
    lineHeight: 16,
  },

  disclaimer: {
    marginTop: 24, fontSize: 11, color: colors.textSecondary,
    textAlign: 'center', fontStyle: 'italic', lineHeight: 16,
  },
});
