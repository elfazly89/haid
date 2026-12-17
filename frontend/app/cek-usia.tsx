import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import HeaderBack from '../src/HeaderBack';
import DateInput from '../src/DateInput';
import { api } from '../src/api';
import { useAuth } from '../src/auth';
import { colors } from '../src/theme';

type HijriDateDetail = {
  year: number;
  month: number;
  day: number;
  month_name: string;
  formatted: string;
  iso: string;
};

type GregorianDateDetail = {
  year: number;
  month: number;
  day: number;
  month_name: string;
  formatted: string;
  iso: string;
};

type CountdownDetail = {
  days: number;
  years: number;
  months: number;
  remaining_days: number;
  formatted: string;
};

type HijriAgeResult = {
  birth_date_gregorian: GregorianDateDetail;
  birth_date_hijri: HijriDateDetail;
  current_date_gregorian: GregorianDateDetail;
  current_date_hijri: HijriDateDetail;
  age_hijri: {
    years: number;
    months: number;
    days: number;
    total_days: number;
    formatted: string;
  };
  exact_9th_gregorian: GregorianDateDetail;
  exact_9th_hijri: HijriDateDetail;
  threshold_gregorian: GregorianDateDetail;
  threshold_hijri: HijriDateDetail;
  is_eligible: boolean;
  status_label: string;
  status_type: 'eligible' | 'not_eligible';
  countdown: CountdownDetail | null;
  fiqh_explanation: string;
};

export default function CekUsiaScreen() {
  const { user } = useAuth();
  const [birthDate, setBirthDate] = useState<string>(user?.birth_date || '');
  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<HijriAgeResult | null>(null);

  const handleCalculate = async () => {
    if (!birthDate) {
      Alert.alert('Perhatian', 'Silakan pilih tanggal lahir terlebih dahulu.');
      return;
    }

    if (!/^\d{4}-\d{2}-\d{2}$/.test(birthDate)) {
      Alert.alert('Format Tidak Valid', 'Format tanggal lahir harus YYYY-MM-DD.');
      return;
    }

    setLoading(true);
    try {
      const res = await api.post<HijriAgeResult>('/check-hijri-age', {
        birth_date: birthDate,
      });
      setResult(res.data);
    } catch (e: any) {
      const msg = e?.response?.data?.detail || 'Gagal menghitung usia Hijriyah. Pastikan tanggal valid.';
      Alert.alert('Gagal Memproses', msg);
    } finally {
      setLoading(false);
    }
  };

  const handleUseMyBirthDate = () => {
    if (user?.birth_date) {
      setBirthDate(user.birth_date);
    }
  };

  const handleReset = () => {
    setBirthDate('');
    setResult(null);
  };

  return (
    <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
      <HeaderBack
        title="Kalkulator Usia Hijriyah"
        subtitle="Validasi batas usia haid 9 th - 16 hr"
        rightElement={
          result ? (
            <TouchableOpacity onPress={handleReset} style={styles.resetBtn} testID="reset-calc-btn">
              <Ionicons name="refresh" size={20} color={colors.primary} />
            </TouchableOpacity>
          ) : null
        }
      />

      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        {/* Input Card */}
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Pilih Tanggal Lahir (Masehi)</Text>

          <View style={{ marginTop: 10 }}>
            <DateInput
              testID="hijri-birth-input"
              value={birthDate}
              onChange={(val) => {
                setBirthDate(val);
                setResult(null);
              }}
              placeholder="Pilih tanggal lahir (Masehi)"
              maxDate={new Date()}
              title="Pilih Tanggal Lahir"
            />
          </View>

          {/* Quick chip for profile birth date */}
          {user?.birth_date && user.birth_date !== birthDate ? (
            <TouchableOpacity
              style={styles.chipButton}
              onPress={handleUseMyBirthDate}
              testID="use-profile-date-chip"
            >
              <Ionicons name="person-circle-outline" size={16} color={colors.primary} />
              <Text style={styles.chipText}>Gunakan tanggal lahir saya ({user.birth_date})</Text>
            </TouchableOpacity>
          ) : null}

          {/* Calculate Button */}
          <TouchableOpacity
            testID="calculate-hijri-button"
            style={[styles.calcButton, loading && { opacity: 0.7 }]}
            onPress={handleCalculate}
            disabled={loading}
            activeOpacity={0.8}
          >
            {loading ? (
              <ActivityIndicator color="#fff" />
            ) : (
              <>
                <Ionicons name="sparkles" size={18} color="#fff" />
                <Text style={styles.calcButtonText}>Hitung Usia & Batas Haid</Text>
              </>
            )}
          </TouchableOpacity>
        </View>

        {/* Result Section */}
        {result ? (
          <View style={styles.resultSection} testID="hijri-result-section">
            {/* Status Banner */}
            <View
              style={[
                styles.statusBanner,
                result.is_eligible ? styles.statusBannerEligible : styles.statusBannerNotEligible,
              ]}
              testID="status-banner"
            >
              <View
                style={[
                  styles.statusIconCircle,
                  { backgroundColor: result.is_eligible ? '#2E7D32' : '#C62828' },
                ]}
              >
                <Ionicons
                  name={result.is_eligible ? 'checkmark-circle' : 'alert-circle'}
                  size={26}
                  color="#fff"
                />
              </View>
              <View style={{ flex: 1, marginLeft: 12 }}>
                <Text
                  style={[
                    styles.statusBannerLabel,
                    { color: result.is_eligible ? '#1B5E20' : '#B71C1C' },
                  ]}
                >
                  {result.status_label}
                </Text>
                <Text style={styles.statusBannerSub}>
                  {result.is_eligible
                    ? 'Darah yang keluar memenuhi kriteria usia minimal haid.'
                    : 'Darah yang keluar sebelum batas ini dihukumi istihadhoh (darah penyakit).'}
                </Text>
              </View>
            </View>

            {/* Countdown Banner if Not Eligible */}
            {result.countdown ? (
              <View style={styles.countdownCard} testID="countdown-card">
                <View style={styles.countdownHeader}>
                  <Ionicons name="time" size={20} color="#E65100" />
                  <Text style={styles.countdownTitle}>Hitung Mundur Batas Minimal</Text>
                </View>
                <Text style={styles.countdownValue}>{result.countdown.formatted}</Text>
                <Text style={styles.countdownSub}>
                  ({result.countdown.days} hari lagi menuju batas sah haid)
                </Text>
              </View>
            ) : null}

            {/* Detail Grid Card */}
            <View style={styles.card}>
              <Text style={styles.cardTitle}>Rincian Konversi Kalender</Text>

              {/* Tanggal Lahir */}
              <View style={styles.detailRow}>
                <View style={styles.detailCol}>
                  <Text style={styles.detailLabel}>Lahir (Masehi)</Text>
                  <Text style={styles.detailValue}>{result.birth_date_gregorian.formatted}</Text>
                </View>
                <Ionicons name="arrow-forward" size={18} color={colors.textSecondary} />
                <View style={[styles.detailCol, { alignItems: 'flex-end' }]}>
                  <Text style={styles.detailLabel}>Lahir (Hijriyah)</Text>
                  <Text style={[styles.detailValue, { color: colors.primaryDark }]}>
                    {result.birth_date_hijri.formatted}
                  </Text>
                </View>
              </View>

              <View style={styles.divider} />

              {/* Usia Hijriyah Saat Ini */}
              <View style={styles.ageBox}>
                <Text style={styles.ageBoxLabel}>Usia Hijriyah Saat Ini</Text>
                <Text style={styles.ageBoxValue} testID="hijri-age-value">
                  {result.age_hijri.formatted}
                </Text>
                <Text style={styles.ageBoxSub}>
                  Per tanggal hari ini: {result.current_date_gregorian.formatted} ({result.current_date_hijri.formatted})
                </Text>
              </View>

              <View style={styles.divider} />

              {/* Batas Minimal Haid */}
              <View style={styles.thresholdBox}>
                <View style={styles.thresholdHeader}>
                  <Ionicons name="shield-checkmark" size={18} color="#6C3483" />
                  <Text style={styles.thresholdTitle}>Batas Minimal Usia Haid (9 th - 16 hr)</Text>
                </View>
                <View style={styles.thresholdRow}>
                  <Text style={styles.thresholdItemLabel}>Kalender Masehi:</Text>
                  <Text style={styles.thresholdItemValue}>{result.threshold_gregorian.formatted}</Text>
                </View>
                <View style={styles.thresholdRow}>
                  <Text style={styles.thresholdItemLabel}>Kalender Hijriyah:</Text>
                  <Text style={[styles.thresholdItemValue, { color: colors.primaryDark }]}>
                    {result.threshold_hijri.formatted}
                  </Text>
                </View>
                <View style={[styles.thresholdRow, { marginTop: 4, opacity: 0.8 }]}>
                  <Text style={styles.thresholdItemLabel}>Genap 9 Th Penuh:</Text>
                  <Text style={styles.thresholdItemValue}>
                    {result.exact_9th_gregorian.formatted} ({result.exact_9th_hijri.formatted})
                  </Text>
                </View>
              </View>
            </View>

            {/* Fiqh Explanation Card */}
            <View style={styles.fiqhCard}>
              <View style={styles.fiqhHeader}>
                <Ionicons name="book" size={20} color={colors.primaryDark} />
                <Text style={styles.fiqhTitle}>Kaidah Fikih Syafi'i</Text>
              </View>
              <Text style={styles.fiqhExplanation}>{result.fiqh_explanation}</Text>

              <View style={styles.dalilBox}>
                <Text style={styles.dalilArab}>
                  أَقَلُّ سِنٍّ تَحِيضُ فِيهِ الْمَرْأَةُ تِسْعُ سِنِينَ قَمَرِيَّةٍ تَقْرِيبًا فَلَا يَضُرُّ نَقْصُ دُونَ سِتَّةَ عَشَرَ يَوْمًا
                </Text>
                <Text style={styles.dalilArti}>
                  "Batas minimal usia perempuan mengalami haid adalah 9 tahun qamariyah secara taqribi (perkiraan),
                  maka tidak mengapa bila kurangnya kurang dari 16 hari." Jadi usia minimal: genap 9 tahun Hijriyah dikurangi 15 hari. (Teks menunggu persetujuan ustadz/ustadzah.) (Kitab Fathul Qorib & Syarah Al-Iqna')
                </Text>
              </View>
            </View>
          </View>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: colors.background,
  },
  resetBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scroll: {
    padding: 18,
    paddingBottom: 40,
  },
  card: {
    backgroundColor: colors.surface,
    borderRadius: 20,
    padding: 20,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: colors.border,
    shadowColor: colors.shadow,
    shadowOpacity: 0.6,
    shadowRadius: 10,
    shadowOffset: { width: 0, height: 3 },
    elevation: 3,
  },
  cardTitle: {
    fontSize: 15,
    fontWeight: '700',
    color: colors.text,
  },
  chipButton: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    backgroundColor: '#F3EDF7',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 12,
    marginTop: 10,
  },
  chipText: {
    fontSize: 12,
    color: colors.primaryDark,
    fontWeight: '600',
    marginLeft: 6,
  },
  calcButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.primary,
    borderRadius: 14,
    paddingVertical: 14,
    marginTop: 18,
    gap: 8,
  },
  calcButtonText: {
    color: '#fff',
    fontSize: 15,
    fontWeight: '600',
  },
  resultSection: {
    marginTop: 4,
  },
  statusBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 16,
    borderRadius: 18,
    marginBottom: 14,
    borderWidth: 1.5,
  },
  statusBannerEligible: {
    backgroundColor: '#E8F5E9',
    borderColor: '#A5D6A7',
  },
  statusBannerNotEligible: {
    backgroundColor: '#FFEBEE',
    borderColor: '#FFCDD2',
  },
  statusIconCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: 'center',
    justifyContent: 'center',
  },
  statusBannerLabel: {
    fontSize: 15,
    fontWeight: '700',
  },
  statusBannerSub: {
    fontSize: 12,
    color: colors.textSecondary,
    marginTop: 2,
    lineHeight: 16,
  },
  countdownCard: {
    backgroundColor: '#FFF3E0',
    borderRadius: 16,
    padding: 16,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: '#FFE0B2',
  },
  countdownHeader: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  countdownTitle: {
    fontSize: 13,
    fontWeight: '700',
    color: '#E65100',
    marginLeft: 6,
  },
  countdownValue: {
    fontSize: 22,
    fontWeight: '800',
    color: '#BF360C',
    marginTop: 8,
  },
  countdownSub: {
    fontSize: 12,
    color: '#E65100',
    marginTop: 2,
  },
  detailRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: 12,
  },
  detailCol: {
    flex: 1,
  },
  detailLabel: {
    fontSize: 11,
    color: colors.textSecondary,
    marginBottom: 2,
  },
  detailValue: {
    fontSize: 14,
    fontWeight: '700',
    color: colors.text,
  },
  divider: {
    height: 1,
    backgroundColor: colors.border,
    marginVertical: 14,
  },
  ageBox: {
    backgroundColor: colors.background,
    borderRadius: 14,
    padding: 14,
    alignItems: 'center',
  },
  ageBoxLabel: {
    fontSize: 12,
    color: colors.textSecondary,
    fontWeight: '600',
  },
  ageBoxValue: {
    fontSize: 20,
    fontWeight: '800',
    color: colors.primaryDark,
    marginTop: 4,
  },
  ageBoxSub: {
    fontSize: 11,
    color: colors.textSecondary,
    marginTop: 4,
    textAlign: 'center',
  },
  thresholdBox: {
    backgroundColor: '#FAF5FC',
    borderRadius: 14,
    padding: 14,
    borderWidth: 1,
    borderColor: '#E8D5F0',
  },
  thresholdHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  thresholdTitle: {
    fontSize: 12,
    fontWeight: '700',
    color: '#5C2D74',
    marginLeft: 6,
  },
  thresholdRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 3,
  },
  thresholdItemLabel: {
    fontSize: 12,
    color: colors.textSecondary,
  },
  thresholdItemValue: {
    fontSize: 12,
    fontWeight: '700',
    color: colors.text,
  },
  fiqhCard: {
    backgroundColor: colors.surface,
    borderRadius: 20,
    padding: 20,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: colors.border,
  },
  fiqhHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 10,
  },
  fiqhTitle: {
    fontSize: 15,
    fontWeight: '700',
    color: colors.primaryDark,
    marginLeft: 8,
  },
  fiqhExplanation: {
    fontSize: 13,
    color: colors.text,
    lineHeight: 20,
  },
  dalilBox: {
    backgroundColor: colors.background,
    borderRadius: 12,
    padding: 14,
    marginTop: 14,
    borderLeftWidth: 3,
    borderLeftColor: colors.primary,
  },
  dalilArab: {
    fontSize: 15,
    lineHeight: 24,
    color: '#333',
    textAlign: 'right',
    fontWeight: '600',
  },
  dalilArti: {
    fontSize: 11,
    color: colors.textSecondary,
    marginTop: 8,
    lineHeight: 16,
    fontStyle: 'italic',
  },
});
