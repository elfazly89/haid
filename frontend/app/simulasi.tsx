import React, { useState, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Platform,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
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
  addDays,
  differenceInCalendarDays,
} from 'date-fns';
import { id as localeId } from 'date-fns/locale';

import { api, tzOffsetMenit } from '../src/api';
import { colors, statusLabel, bloodColorLabel } from '../src/theme';
import {
  BloodColor, FiqhDay, IngatanAdat, INGATAN_BAWAAN, SimulationRange, SimulationResult,
  alasanPenolakan, keteranganBersuci, petaHarian, rapikanIngatan,
} from '../src/fiqhTypes';
import IngatanAdatForm from '../src/IngatanAdatForm';

/** Tanggal berurutan dengan status dan cara bersuci yang sama digabung. */
function rentangBersuci(days: FiqhDay[]): { awal: string; akhir: string; hari: FiqhDay }[] {
  const hasil: { awal: string; akhir: string; hari: FiqhDay }[] = [];
  for (const d of days) {
    const akhir = hasil[hasil.length - 1];
    if (akhir && akhir.hari.status === d.status && akhir.hari.bersuci === d.bersuci
        && differenceInCalendarDays(parseISO(d.date), parseISO(akhir.akhir)) === 1) {
      akhir.akhir = d.date;
    } else {
      hasil.push({ awal: d.date, akhir: d.date, hari: d });
    }
  }
  return hasil;
}

const AVAILABLE_COLORS: BloodColor[] = ['dark_red', 'black', 'brown', 'yellow', 'spotting'];

export default function SimulasiScreen() {
  const router = useRouter();

  // Calendar month state
  const [currentMonth, setCurrentMonth] = useState<Date>(new Date());

  // Fiqh Case Parameters
  const [hasHistory, setHasHistory] = useState<boolean>(true); // Mu'tadah vs Mubtada'ah
  const [kebiasaanHari, setKebiasaanHari] = useState<number>(7);
  const [ingatan, setIngatan] = useState<IngatanAdat>(INGATAN_BAWAAN);

  // Active color chosen for drawing ranges
  const [activeColor, setActiveColor] = useState<BloodColor>('dark_red');

  // List of selected blood ranges (supports multi-range / multi-select!)
  const [ranges, setRanges] = useState<SimulationRange[]>([]);

  // Pending start date when user taps start date and is waiting to tap end date
  const [pendingStartDate, setPendingStartDate] = useState<string | null>(null);

  // Calculation Results
  const [calculating, setCalculating] = useState<boolean>(false);
  const [result, setResult] = useState<SimulationResult | null>(null);

  // Week starts on Sunday (Ahad)
  const monthStart = startOfMonth(currentMonth);
  const monthEnd = endOfMonth(currentMonth);
  const calStart = startOfWeek(monthStart, { weekStartsOn: 0 });
  const calEnd = endOfWeek(monthEnd, { weekStartsOn: 0 });
  const calDays = eachDayOfInterval({ start: calStart, end: calEnd });

  // Weekday labels starting on Ahad/Sunday as requested: Ah, Sen, Sel, Rab, Kam, Jum, Sab
  const weekDayLabels = ['Ah', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab'];

  // Map each date to range status for easy rendering
  const rangeDayMap = useMemo(() => {
    const map: Record<
      string,
      {
        rangeId: string;
        rangeIndex: number;
        color: BloodColor;
        isStart: boolean;
        isEnd: boolean;
        isMiddle: boolean;
        isSingleDay: boolean;
      }
    > = {};

    ranges.forEach((r, idx) => {
      try {
        const start = parseISO(r.startDate);
        const end = parseISO(r.endDate);
        const isSingleDay = r.startDate === r.endDate;
        const days = eachDayOfInterval({ start, end });

        days.forEach((d) => {
          const key = format(d, 'yyyy-MM-dd');
          const isStart = key === r.startDate;
          const isEnd = key === r.endDate;
          const isMiddle = !isStart && !isEnd;

          map[key] = {
            rangeId: r.id,
            rangeIndex: idx,
            color: r.color,
            isStart,
            isEnd,
            isMiddle,
            isSingleDay,
          };
        });
      } catch (e) {
        console.warn('Error expanding range days', e);
      }
    });

    return map;
  }, [ranges]);

  // Handle date press on calendar
  const handleDayPress = (day: Date) => {
    const dateStr = format(day, 'yyyy-MM-dd');
    setResult(null); // Invalidate calculation results on edit

    // Case 1: Currently choosing end date (pendingStartDate is set)
    if (pendingStartDate) {
      if (dateStr === pendingStartDate) {
        // Tapped the same date -> Commit as single-day range
        const newRange: SimulationRange = {
          id: `range_${Date.now()}`,
          startDate: pendingStartDate,
          endDate: pendingStartDate,
          color: activeColor,
          eventType: 'haid',
        };
        setRanges((prev) => [...prev, newRange]);
        setPendingStartDate(null);
      } else if (dateStr > pendingStartDate) {
        // Tapped a later date -> Commit as range from pendingStartDate to dateStr
        const newRange: SimulationRange = {
          id: `range_${Date.now()}`,
          startDate: pendingStartDate,
          endDate: dateStr,
          color: activeColor,
          eventType: 'haid',
        };
        setRanges((prev) => [...prev, newRange]);
        setPendingStartDate(null);
      } else {
        // Tapped an earlier date -> Reset pending start date to this earlier date
        setPendingStartDate(dateStr);
      }
      return;
    }

    // Case 2: Not in pending selection
    // Check if the tapped date already belongs to an existing range
    const existing = rangeDayMap[dateStr];
    if (existing) {
      // Remove this existing range so user can re-select or delete it
      setRanges((prev) => prev.filter((r) => r.id !== existing.rangeId));
      return;
    }

    // Otherwise, start a new range selection
    setPendingStartDate(dateStr);
  };

  // Remove a specific range
  const handleRemoveRange = (rangeId: string) => {
    setRanges((prev) => prev.filter((r) => r.id !== rangeId));
    setResult(null);
  };

  // Reset all
  const handleReset = () => {
    setRanges([]);
    setPendingStartDate(null);
    setHasHistory(true);
    setKebiasaanHari(7);
    setIngatan(INGATAN_BAWAAN);
    setResult(null);
  };

  // Calculate Status Hukum
  const handleCalculate = async () => {
    if (ranges.length === 0 && !pendingStartDate) {
      const msg = 'Silakan pilih rentang tanggal darah pada kalender terlebih dahulu.';
      if (Platform.OS === 'web') window.alert(msg);
      else Alert.alert('Peringatan', msg);
      return;
    }

    // Include pendingStartDate as single day if left uncommitted
    let finalRanges = [...ranges];
    if (pendingStartDate) {
      finalRanges.push({
        id: `range_${Date.now()}`,
        startDate: pendingStartDate,
        endDate: pendingStartDate,
        color: activeColor,
        eventType: 'haid',
      });
      setRanges(finalRanges);
      setPendingStartDate(null);
    }

    setCalculating(true);

    // Format logs for backend API
    const apiLogs = finalRanges.map((r) => {
      const start = parseISO(r.startDate);
      const end = addDays(parseISO(r.endDate), 1); // inclusive end
      return {
        start_time: start.toISOString(),
        end_time: end.toISOString(),
        color: r.color,
        event_type: r.eventType || 'haid',
      };
    });

    try {
      const res = await api.post('/simulate', {
        logs: apiLogs,
        has_history: hasHistory,
        kebiasaan_haid_hari: kebiasaanHari,
        tz_offset_menit: tzOffsetMenit(),
        ...(hasHistory ? rapikanIngatan(ingatan) : {}),
      });

      const data = res.data;

      setResult({
        current_status: data.current_status,
        ibadah: data.ibadah,
        instruksi: data.instruksi || '',
        periods: data.periods || [],
        fiqh_explanations: data.fiqh_explanations || [],
        dayClassification: petaHarian(data.days),
        days: data.days || [],
        data_kurang: data.data_kurang || [],
      });
    } catch (e) {
      console.warn('Backend API /simulate gagal:', e);
      setResult(null);
      // 422: isian ditolak, tampilkan alasannya; selain itu masalah koneksi atau server.
      const alasan = alasanPenolakan(e);
      const msg = alasan
        ? `Isian simulasi ditolak: ${alasan}`
        : 'Simulasi butuh koneksi ke server. Periksa internet lalu coba lagi.';
      if (Platform.OS === 'web') window.alert(msg);
      else Alert.alert('Peringatan', msg);
    } finally {
      setCalculating(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity
          onPress={() => router.back()}
          style={styles.backButton}
          accessibilityLabel="Kembali"
        >
          <Ionicons name="arrow-back" size={24} color={colors.text} />
        </TouchableOpacity>
        <View style={styles.headerTitleContainer}>
          <Text style={styles.headerTitle}>Simulasi Kasus Fikih</Text>
          <Text style={styles.headerSubtitle}>Hitung Status Haid, Suci & Istihadhoh</Text>
        </View>
        <TouchableOpacity
          onPress={handleReset}
          style={styles.resetButton}
          accessibilityLabel="Reset Simulasi"
        >
          <Ionicons name="refresh-outline" size={22} color={colors.primary} />
        </TouchableOpacity>
      </View>

      <ScrollView contentContainerStyle={styles.scroll} showsVerticalScrollIndicator={false}>
        {/* Case Configuration Card */}
        <View style={styles.card}>
          <View style={styles.cardHeader}>
            <Ionicons name="person-circle-outline" size={20} color={colors.primary} />
            <Text style={styles.cardTitle}>Profil & Ketentuan Kasus</Text>
          </View>

          <View style={styles.caseTypeRow}>
            <TouchableOpacity
              style={[styles.caseTypeBtn, hasHistory && styles.caseTypeBtnActive]}
              onPress={() => {
                setHasHistory(true);
                setResult(null);
              }}
            >
              <Text style={[styles.caseTypeText, hasHistory && styles.caseTypeTextActive]}>
                Mu'tadah (Pernah Haid)
              </Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={[styles.caseTypeBtn, !hasHistory && styles.caseTypeBtnActive]}
              onPress={() => {
                setHasHistory(false);
                setResult(null);
              }}
            >
              <Text style={[styles.caseTypeText, !hasHistory && styles.caseTypeTextActive]}>
                Mubtada'ah (Pertama Kali)
              </Text>
            </TouchableOpacity>
          </View>

          {hasHistory && (
            <View style={styles.habitRow}>
              <Text style={styles.habitLabel}>Durasi Kebiasaan Siklus Lalu:</Text>
              <View style={styles.stepperContainer}>
                <TouchableOpacity
                  style={styles.stepBtn}
                  onPress={() => {
                    setKebiasaanHari((prev) => Math.max(1, prev - 1));
                    setResult(null);
                  }}
                >
                  <Ionicons name="remove" size={18} color={colors.primaryDark} />
                </TouchableOpacity>
                <Text style={styles.stepValue}>{kebiasaanHari} Hari</Text>
                <TouchableOpacity
                  style={styles.stepBtn}
                  onPress={() => {
                    setKebiasaanHari((prev) => Math.min(15, prev + 1));
                    setResult(null);
                  }}
                >
                  <Ionicons name="add" size={18} color={colors.primaryDark} />
                </TouchableOpacity>
              </View>
            </View>
          )}

          {hasHistory && (
            <IngatanAdatForm
              value={ingatan}
              onChange={(v) => { setIngatan(v); setResult(null); }}
              testIDPrefix="sim-ingatan"
            />
          )}
        </View>

        {/* Calendar Card (Matching uploaded reference design) */}
        <View style={styles.calendarCard}>
          {/* Blood Color Palette Selector */}
          <View style={styles.colorPaletteSection}>
            <Text style={styles.colorPaletteTitle}>Warna Darah:</Text>
            <View style={styles.colorPillsRow}>
              {AVAILABLE_COLORS.map((c) => {
                const isSelected = activeColor === c;
                return (
                  <TouchableOpacity
                    key={c}
                    style={[styles.colorPill, isSelected && styles.colorPillActive]}
                    onPress={() => setActiveColor(c)}
                  >
                    <View
                      style={[styles.colorDot, { backgroundColor: colors.bloodColors[c] }]}
                    />
                    <Text
                      style={[styles.colorPillText, isSelected && styles.colorPillTextActive]}
                    >
                      {bloodColorLabel[c]}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </View>
          </View>

          {/* Month Header with Centered Month Name (Desember / etc) */}
          <View style={styles.monthHeaderRow}>
            <TouchableOpacity
              onPress={() => setCurrentMonth(subMonths(currentMonth, 1))}
              style={styles.navBtn}
            >
              <Ionicons name="chevron-back" size={22} color={colors.text} />
            </TouchableOpacity>
            <Text style={styles.monthTitleText}>
              {format(currentMonth, 'MMMM yyyy', { locale: localeId })}
            </Text>
            <TouchableOpacity
              onPress={() => setCurrentMonth(addMonths(currentMonth, 1))}
              style={styles.navBtn}
            >
              <Ionicons name="chevron-forward" size={22} color={colors.text} />
            </TouchableOpacity>
          </View>

          {/* Weekday Row: Ah, Sen, Sel, Rab, Kam, Jum, Sab */}
          <View style={styles.weekdayRow}>
            {weekDayLabels.map((w, idx) => (
              <View key={idx} style={styles.weekdayCol}>
                <Text style={styles.weekdayText}>{w}</Text>
              </View>
            ))}
          </View>

          {/* Days Grid with Range Selection Styling */}
          <View style={styles.daysGrid}>
            {calDays.map((day, idx) => {
              const inMonth = isSameMonth(day, currentMonth);
              const dateStr = format(day, 'yyyy-MM-dd');
              const rangeInfo = rangeDayMap[dateStr];
              const isPendingStart = pendingStartDate === dateStr;

              // Check if post-calculation status exists
              const calcStatus = result ? result.dayClassification[dateStr] : null;

              // Base theme color for this range
              const themeColor = rangeInfo
                ? colors.bloodColors[rangeInfo.color] || '#1976D2'
                : isPendingStart
                ? colors.bloodColors[activeColor] || '#1976D2'
                : '#1976D2';

              const softTint = rangeInfo
                ? (colors.bloodColors[rangeInfo.color] || '#1976D2') + '25'
                : themeColor + '25';

              return (
                <View key={idx} style={styles.cellOuterWrapper}>
                  {/* Connecting Capsule Band for Multi-Day Range */}
                  {rangeInfo && !rangeInfo.isSingleDay && !calcStatus && (
                    <>
                      {/* Left band (connects from left if middle or end) */}
                      {(rangeInfo.isMiddle || rangeInfo.isEnd) && (
                        <View style={[styles.bandLeft, { backgroundColor: softTint }]} />
                      )}
                      {/* Right band (connects to right if start or middle) */}
                      {(rangeInfo.isStart || rangeInfo.isMiddle) && (
                        <View style={[styles.bandRight, { backgroundColor: softTint }]} />
                      )}
                    </>
                  )}

                  {/* Date Button Cell */}
                  <TouchableOpacity
                    style={[
                      styles.cellButton,
                      // Pending Start Date -> Solid Circle
                      isPendingStart && [
                        styles.solidCircle,
                        { backgroundColor: themeColor },
                      ],
                      // Single Day Bleeding -> Solid Circle
                      rangeInfo?.isSingleDay && [
                        styles.solidCircle,
                        { backgroundColor: themeColor },
                      ],
                      // Range Start Date -> Solid Circle (like 15 in image)
                      rangeInfo?.isStart &&
                        !rangeInfo.isSingleDay && [
                          styles.solidCircle,
                          { backgroundColor: themeColor },
                        ],
                      // Range End Date -> Outlined Circle (like 17 in image)
                      rangeInfo?.isEnd &&
                        !rangeInfo.isSingleDay && [
                          styles.outlineCircle,
                          { borderColor: themeColor },
                        ],
                      // Post Calculation Color Override
                      calcStatus && [
                        styles.solidCircle,
                        { backgroundColor: colors.status[calcStatus] },
                      ],
                    ]}
                    onPress={() => handleDayPress(day)}
                    activeOpacity={0.75}
                  >
                    <Text
                      style={[
                        styles.dateNumberText,
                        !inMonth && styles.dateNumberOutOfMonth,
                        // White text for solid start circle, single day, or post-calculation
                        (isPendingStart ||
                          rangeInfo?.isSingleDay ||
                          (rangeInfo?.isStart && !rangeInfo?.isSingleDay) ||
                          calcStatus) &&
                          styles.dateNumberWhite,
                        // Dark text for outlined end circle or in-between dates
                        (rangeInfo?.isMiddle ||
                          (rangeInfo?.isEnd && !rangeInfo?.isSingleDay)) &&
                          styles.dateNumberDark,
                      ]}
                    >
                      {format(day, 'd')}
                    </Text>
                  </TouchableOpacity>
                </View>
              );
            })}
          </View>

          {/* Interactive Hint */}
          <View style={styles.hintContainer}>
            <Ionicons name="information-circle-outline" size={16} color={colors.textSecondary} />
            <Text style={styles.hintText}>
              {pendingStartDate
                ? 'Sentuh tanggal selesai untuk menyelesaikan rentang darah.'
                : 'Sentuh tanggal awal lalu tanggal akhir. Sentuh tanggal baru untuk menambah rentang kedua (kasus darah keluar lagi).'}
            </Text>
          </View>

          {/* Selected Ranges Summary (Multi-Select Chips) */}
          {ranges.length > 0 && (
            <View style={styles.rangesSummarySection}>
              <Text style={styles.rangesSummaryTitle}>Periode Darah Terpilih ({ranges.length}):</Text>
              <View style={styles.rangeChipsRow}>
                {ranges.map((r, idx) => {
                  const s = parseISO(r.startDate);
                  const e = parseISO(r.endDate);
                  const dur = differenceInCalendarDays(e, s) + 1;
                  return (
                    <View key={r.id} style={styles.rangeSummaryChip}>
                      <View
                        style={[
                          styles.chipColorDot,
                          { backgroundColor: colors.bloodColors[r.color] },
                        ]}
                      />
                      <Text style={styles.rangeSummaryText}>
                        P{idx + 1}: {format(s, 'd MMM', { locale: localeId })} -{' '}
                        {format(e, 'd MMM', { locale: localeId })} ({dur} hr)
                      </Text>
                      <TouchableOpacity
                        onPress={() => handleRemoveRange(r.id)}
                        style={styles.chipRemoveBtn}
                        accessibilityLabel="Hapus periode ini"
                      >
                        <Ionicons name="close-circle" size={16} color={colors.textSecondary} />
                      </TouchableOpacity>
                    </View>
                  );
                })}
              </View>
            </View>
          )}
        </View>

        {/* Calculate Button */}
        <TouchableOpacity
          style={styles.calcButton}
          onPress={handleCalculate}
          disabled={calculating}
          activeOpacity={0.85}
        >
          {calculating ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <View style={styles.calcButtonContent}>
              <Ionicons name="calculator-outline" size={22} color="#FFFFFF" />
              <Text style={styles.calcButtonText}>Kalkulasi Status Hukum</Text>
            </View>
          )}
        </TouchableOpacity>

        {/* Results Section */}
        {result && (
          <View style={styles.resultCard}>
            <View style={styles.resultHeader}>
              <Ionicons name="ribbon-outline" size={24} color={colors.primary} />
              <Text style={styles.resultHeaderTitle}>Hasil Analisis Fikih Syafi'i</Text>
            </View>

            {/* Main Status Badge */}
            <View style={styles.mainStatusRow}>
              <Text style={styles.mainStatusLabel}>Status Utama Kasus:</Text>
              <View
                style={[
                  styles.statusBadge,
                  { backgroundColor: colors.status[result.current_status] },
                ]}
              >
                <Text style={styles.statusBadgeText}>{statusLabel[result.current_status]}</Text>
              </View>
            </View>

            {/* Ibadah Status Grid */}
            <View style={styles.ibadahGrid}>
              <View style={styles.ibadahItem}>
                <Ionicons
                  name={result.ibadah.shalat === 'wajib' ? 'checkmark-circle' : 'close-circle'}
                  size={24}
                  color={result.ibadah.shalat === 'wajib' ? colors.status.SUCI : colors.danger}
                />
                <Text style={styles.ibadahTitle}>Shalat</Text>
                <Text
                  style={[
                    styles.ibadahValue,
                    {
                      color: result.ibadah.shalat === 'wajib' ? colors.status.SUCI : colors.danger,
                    },
                  ]}
                >
                  {result.ibadah.shalat.toUpperCase()}
                </Text>
              </View>

              <View style={styles.ibadahItem}>
                <Ionicons
                  name={result.ibadah.puasa === 'wajib' ? 'checkmark-circle' : 'close-circle'}
                  size={24}
                  color={result.ibadah.puasa === 'wajib' ? colors.status.SUCI : colors.danger}
                />
                <Text style={styles.ibadahTitle}>Puasa</Text>
                <Text
                  style={[
                    styles.ibadahValue,
                    {
                      color: result.ibadah.puasa === 'wajib' ? colors.status.SUCI : colors.danger,
                    },
                  ]}
                >
                  {result.ibadah.puasa.toUpperCase()}
                </Text>
              </View>
            </View>

            {/* Instruction Box */}
            <View style={styles.instructionBox}>
              <Ionicons name="information-circle-outline" size={20} color={colors.primaryDark} />
              <Text style={styles.instructionText}>{result.instruksi}</Text>
            </View>

            {/* Cara bersuci per rentang tanggal: hari ragu (mandi tiap fardhu) dibedakan dari mandi sekali */}
            {result.days.some((d) => d.status === 'RAGU' || d.bersuci === 'mandi') && (
              <View style={styles.explanationsSection} testID="sim-bersuci">
                <Text style={styles.explanationsTitle}>Cara Bersuci per Tanggal:</Text>
                {rentangBersuci(result.days).map((r) => (
                  <View key={r.awal} style={styles.explanationItem}>
                    <View style={[styles.chipColorDot, { backgroundColor: colors.status[r.hari.status], marginTop: 4 }]} />
                    <Text style={styles.explanationText}>
                      {format(parseISO(r.awal), 'd MMM', { locale: localeId })}
                      {r.akhir !== r.awal ? ` - ${format(parseISO(r.akhir), 'd MMM', { locale: localeId })}` : ''}
                      {` (${statusLabel[r.hari.status]}): ${keteranganBersuci(r.hari)}`}
                    </Text>
                  </View>
                ))}
              </View>
            )}

            {result.data_kurang.some((x) => ['daur', 'qadr_hari', 'jendela', 'hari_mulai'].includes(x)) && (
              <View style={styles.instructionBox} testID="sim-ingatan-kurang">
                <Ionicons name="alert-circle-outline" size={20} color={colors.danger} />
                <Text style={styles.instructionText}>
                  Isian ingatan kebiasaan belum lengkap atau tidak cocok, sehingga dihitung seperti lupa semua.
                </Text>
              </View>
            )}

            {/* Fiqh Explanations according to Madzhab Syafi'i */}
            {result.fiqh_explanations.length > 0 && (
              <View style={styles.explanationsSection}>
                <Text style={styles.explanationsTitle}>Kaidah & Alasan Hukum (Madzhab Syafi'i):</Text>
                {result.fiqh_explanations.map((exp, idx) => (
                  <View key={idx} style={styles.explanationItem}>
                    <Text style={styles.explanationBullet}>•</Text>
                    <Text style={styles.explanationText}>{exp}</Text>
                  </View>
                ))}
              </View>
            )}

            {/* Detailed Period List */}
            {result.periods.length > 0 && (
              <View style={styles.periodListSection}>
                <Text style={styles.explanationsTitle}>Rincian Pembagian Periode:</Text>
                {result.periods.map((p, idx) => (
                  <View key={idx} style={styles.periodRow}>
                    <View
                      style={[
                        styles.periodClassificationBadge,
                        { backgroundColor: colors.status[p.classification] },
                      ]}
                    >
                      <Text style={styles.periodClassificationText}>{statusLabel[p.classification]}</Text>
                    </View>
                    <Text style={styles.periodDatesText}>
                      {format(parseISO(p.start), 'd MMM', { locale: localeId })} -{' '}
                      {format(parseISO(p.end), 'd MMM yyyy', { locale: localeId })}
                    </Text>
                    <Text style={styles.periodTypeText}>({p.type.replace(/_/g, ' ')})</Text>
                  </View>
                ))}
              </View>
            )}
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: colors.background,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
    backgroundColor: colors.surface,
  },
  backButton: {
    padding: 6,
  },
  headerTitleContainer: {
    alignItems: 'center',
  },
  headerTitle: {
    fontSize: 17,
    fontWeight: '700',
    color: colors.text,
  },
  headerSubtitle: {
    fontSize: 11,
    color: colors.textSecondary,
    marginTop: 2,
  },
  resetButton: {
    padding: 6,
  },
  scroll: {
    padding: 16,
    paddingBottom: 40,
  },
  card: {
    backgroundColor: colors.surface,
    borderRadius: 16,
    padding: 16,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: colors.border,
    shadowColor: colors.shadow,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 2,
  },
  cardHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  cardTitle: {
    fontSize: 14,
    fontWeight: '700',
    color: colors.text,
  },
  caseTypeRow: {
    flexDirection: 'row',
    gap: 8,
    marginTop: 12,
  },
  caseTypeBtn: {
    flex: 1,
    paddingVertical: 10,
    paddingHorizontal: 8,
    borderRadius: 10,
    backgroundColor: colors.background,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
  },
  caseTypeBtnActive: {
    backgroundColor: colors.primaryLight + '50',
    borderColor: colors.primary,
  },
  caseTypeText: {
    fontSize: 12,
    color: colors.textSecondary,
    fontWeight: '500',
  },
  caseTypeTextActive: {
    color: colors.primaryDark,
    fontWeight: '700',
  },
  habitRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 14,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  habitLabel: {
    fontSize: 13,
    color: colors.textSecondary,
  },
  stepperContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  stepBtn: {
    width: 32,
    height: 32,
    borderRadius: 8,
    backgroundColor: colors.primaryLight + '60',
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepValue: {
    fontSize: 14,
    fontWeight: '700',
    color: colors.text,
    minWidth: 55,
    textAlign: 'center',
  },

  /* Calendar Card Styling */
  calendarCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 20,
    padding: 16,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: colors.border,
    shadowColor: colors.shadow,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 10,
    elevation: 3,
  },
  colorPaletteSection: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 16,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  colorPaletteTitle: {
    fontSize: 12,
    fontWeight: '600',
    color: colors.textSecondary,
  },
  colorPillsRow: {
    flex: 1,
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
  },
  colorPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingVertical: 4,
    paddingHorizontal: 8,
    borderRadius: 14,
    backgroundColor: colors.background,
    borderWidth: 1,
    borderColor: colors.border,
  },
  colorPillActive: {
    borderColor: colors.primaryDark,
    backgroundColor: colors.primaryLight + '40',
  },
  colorDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
  },
  colorPillText: {
    fontSize: 11,
    color: colors.textSecondary,
  },
  colorPillTextActive: {
    color: colors.text,
    fontWeight: '700',
  },
  monthHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 8,
    marginBottom: 16,
  },
  monthTitleText: {
    fontSize: 20,
    fontWeight: '700',
    color: '#212121',
    letterSpacing: -0.3,
  },
  navBtn: {
    padding: 6,
  },
  weekdayRow: {
    flexDirection: 'row',
    marginBottom: 10,
  },
  weekdayCol: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  weekdayText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#757575',
  },
  daysGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  cellOuterWrapper: {
    width: '14.285%',
    height: 48,
    alignItems: 'center',
    justifyContent: 'center',
    position: 'relative',
    marginVertical: 2,
  },
  bandLeft: {
    position: 'absolute',
    left: 0,
    right: '50%',
    top: 6,
    bottom: 6,
  },
  bandRight: {
    position: 'absolute',
    left: '50%',
    right: 0,
    top: 6,
    bottom: 6,
  },
  cellButton: {
    width: 38,
    height: 38,
    borderRadius: 19,
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 2,
  },
  solidCircle: {
    borderRadius: 19,
  },
  outlineCircle: {
    borderRadius: 19,
    borderWidth: 2,
    backgroundColor: '#FFFFFF',
  },
  dateNumberText: {
    fontSize: 14,
    fontWeight: '500',
    color: '#212121',
  },
  dateNumberOutOfMonth: {
    color: '#BDBDBD',
  },
  dateNumberWhite: {
    color: '#FFFFFF',
    fontWeight: '700',
  },
  dateNumberDark: {
    color: '#212121',
    fontWeight: '700',
  },
  hintContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: 14,
    padding: 10,
    backgroundColor: colors.background,
    borderRadius: 10,
  },
  hintText: {
    flex: 1,
    fontSize: 11,
    color: colors.textSecondary,
    lineHeight: 16,
  },
  rangesSummarySection: {
    marginTop: 14,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  rangesSummaryTitle: {
    fontSize: 12,
    fontWeight: '700',
    color: colors.text,
    marginBottom: 8,
  },
  rangeChipsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  rangeSummaryChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingVertical: 5,
    paddingHorizontal: 10,
    borderRadius: 16,
    backgroundColor: colors.background,
    borderWidth: 1,
    borderColor: colors.border,
  },
  chipColorDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  rangeSummaryText: {
    fontSize: 11,
    fontWeight: '600',
    color: colors.text,
  },
  chipRemoveBtn: {
    padding: 2,
  },
  calcButton: {
    backgroundColor: colors.primary,
    borderRadius: 14,
    paddingVertical: 14,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 20,
    shadowColor: colors.primary,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 3,
  },
  calcButtonContent: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  calcButtonText: {
    fontSize: 15,
    fontWeight: '700',
    color: '#FFFFFF',
  },
  resultCard: {
    backgroundColor: colors.surface,
    borderRadius: 16,
    padding: 18,
    borderWidth: 2,
    borderColor: colors.primaryLight,
    shadowColor: colors.shadow,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1,
    shadowRadius: 10,
    elevation: 3,
  },
  resultHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 14,
    paddingBottom: 10,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  resultHeaderTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: colors.text,
  },
  mainStatusRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 14,
  },
  mainStatusLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: colors.textSecondary,
  },
  statusBadge: {
    paddingHorizontal: 14,
    paddingVertical: 6,
    borderRadius: 20,
  },
  statusBadgeText: {
    color: '#FFFFFF',
    fontWeight: '700',
    fontSize: 13,
  },
  ibadahGrid: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 14,
  },
  ibadahItem: {
    flex: 1,
    alignItems: 'center',
    padding: 12,
    borderRadius: 12,
    backgroundColor: colors.background,
    borderWidth: 1,
    borderColor: colors.border,
  },
  ibadahTitle: {
    fontSize: 12,
    color: colors.textSecondary,
    marginTop: 4,
  },
  ibadahValue: {
    fontSize: 14,
    fontWeight: '800',
    marginTop: 2,
  },
  instructionBox: {
    flexDirection: 'row',
    gap: 10,
    padding: 12,
    backgroundColor: colors.primaryLight + '30',
    borderRadius: 10,
    marginBottom: 14,
  },
  instructionText: {
    flex: 1,
    fontSize: 12,
    color: colors.text,
    lineHeight: 18,
  },
  explanationsSection: {
    marginTop: 8,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  explanationsTitle: {
    fontSize: 13,
    fontWeight: '700',
    color: colors.text,
    marginBottom: 8,
  },
  explanationItem: {
    flexDirection: 'row',
    gap: 8,
    marginBottom: 6,
  },
  explanationBullet: {
    fontSize: 14,
    color: colors.primary,
    fontWeight: '800',
  },
  explanationText: {
    flex: 1,
    fontSize: 12,
    color: colors.textSecondary,
    lineHeight: 18,
  },
  periodListSection: {
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  periodRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginVertical: 4,
  },
  periodClassificationBadge: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 6,
  },
  periodClassificationText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: '700',
  },
  periodDatesText: {
    fontSize: 12,
    color: colors.text,
    fontWeight: '600',
  },
  periodTypeText: {
    fontSize: 11,
    color: colors.textSecondary,
  },
});
