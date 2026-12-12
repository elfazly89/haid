import React, { useCallback, useState } from 'react';
import {
  View, Text, StyleSheet, ScrollView, TouchableOpacity, Alert,
  ActivityIndicator, TextInput, RefreshControl,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { api } from '../../src/api';
import { colors, bloodColorLabel } from '../../src/theme';
import { format } from 'date-fns';
import { id as localeId } from 'date-fns/locale';
import HeaderBack from '../../src/HeaderBack';
import { MENUNGGU_USTADZAH } from '../../src/fiqhTypes';

const BLOOD_COLORS = ['black', 'dark_red', 'brown', 'yellow', 'spotting'] as const;

export default function CatatScreen() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [color, setColor] = useState<string>('dark_red');
  const [eventType, setEventType] = useState<'haid' | 'melahirkan' | 'keguguran'>('haid');
  const [note, setNote] = useState('');

  const load = useCallback(async () => {
    try {
      const res = await api.get('/logs');
      setLogs(res.data);
    } catch (e) {
      console.warn(e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const handleStart = async () => {
    setSubmitting(true);
    try {
      await api.post('/logs', {
        start_time: new Date().toISOString(),
        end_time: null,
        color,
        event_type: eventType,
        note: note || null,
      });
      setNote('');
      await load();
      Alert.alert('Tercatat', 'Darah keluar telah dicatat. Tekan "Berhenti" jika sudah selesai.');
    } catch (e: any) {
      Alert.alert('Gagal', e?.response?.data?.detail || 'Gagal mencatat');
    } finally {
      setSubmitting(false);
    }
  };

  const handleStop = async (id: string) => {
    try {
      await api.post(`/logs/${id}/stop`);
      await load();
    } catch (e: any) {
      Alert.alert('Gagal', e?.response?.data?.detail || 'Gagal menghentikan');
    }
  };

  const handleDelete = async (id: string) => {
    Alert.alert('Hapus catatan?', 'Catatan akan dihapus permanen.', [
      { text: 'Batal', style: 'cancel' },
      {
        text: 'Hapus', style: 'destructive', onPress: async () => {
          await api.delete(`/logs/${id}`);
          await load();
        }
      }
    ]);
  };

  const activeLog = logs.find((l) => !l.end_time);

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <HeaderBack title="Catat Darah" subtitle="Catat dengan jujur sesuai keadaan" />
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={colors.primary} />}
      >

        {activeLog ? (
          <View style={styles.activeCard} testID="active-log-card">
            <View style={styles.activeBadge}>
              <View style={[styles.activeDot, { backgroundColor: colors.danger }]} />
              <Text style={styles.activeBadgeText}>Sedang Keluar</Text>
            </View>
            <Text style={styles.activeMeta}>
              Mulai: {format(new Date(activeLog.start_time), 'd MMM yyyy HH:mm', { locale: localeId })}
            </Text>
            <Text style={styles.activeMeta}>
              Warna: {bloodColorLabel[activeLog.color]} • Jenis: {activeLog.event_type}
            </Text>
            <TouchableOpacity
              testID="stop-bleeding-button"
              style={styles.stopButton}
              onPress={() => handleStop(activeLog.id)}
            >
              <Ionicons name="stop-circle" size={20} color="#fff" />
              <Text style={styles.stopButtonText}>Darah Berhenti Sekarang</Text>
            </TouchableOpacity>
          </View>
        ) : (
          <View style={styles.card}>
            <Text style={styles.section}>Jenis Kejadian</Text>
            <View style={styles.eventRow}>
              {(['haid', 'melahirkan', 'keguguran'] as const).map((ev) => (
                <TouchableOpacity
                  key={ev}
                  testID={`event-${ev}`}
                  style={[styles.eventChip, eventType === ev && styles.eventChipActive]}
                  onPress={() => setEventType(ev)}
                >
                  <Text style={[styles.eventChipText, eventType === ev && styles.eventChipTextActive]}>
                    {ev === 'haid' ? 'Haid' : ev === 'melahirkan' ? 'Melahirkan' : 'Keguguran'}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            <Text style={styles.section}>Warna Darah</Text>
            <View style={styles.colorRow}>
              {BLOOD_COLORS.map((c) => (
                <TouchableOpacity
                  key={c}
                  testID={`color-${c}`}
                  style={styles.colorChip}
                  onPress={() => setColor(c)}
                >
                  <View style={[
                    styles.colorCircle,
                    { backgroundColor: colors.bloodColors[c] },
                    color === c && styles.colorCircleActive,
                  ]} />
                  <Text style={[styles.colorLabel, color === c && styles.colorLabelActive]}>
                    {bloodColorLabel[c]}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            <Text style={styles.hint}>
              {"Kuat-lemah warna dibandingkan dalam satu siklus: Hitam > Merah Tua > Coklat > Kuning > Flek." + MENUNGGU_USTADZAH}
            </Text>

            <Text style={styles.section}>Catatan (opsional)</Text>
            <TextInput
              testID="note-input"
              style={styles.input}
              placeholder="Misal: kram ringan, deras..."
              placeholderTextColor={colors.textSecondary}
              value={note}
              onChangeText={setNote}
            />

            <TouchableOpacity
              testID="start-bleeding-button"
              style={[styles.startButton, submitting && { opacity: 0.6 }]}
              onPress={handleStart}
              disabled={submitting}
            >
              {submitting ? (
                <ActivityIndicator color="#fff" />
              ) : (
                <>
                  <Ionicons name="water" size={20} color="#fff" />
                  <Text style={styles.startButtonText}>Catat Darah Keluar Sekarang</Text>
                </>
              )}
            </TouchableOpacity>
          </View>
        )}

        {/* History */}
        <Text style={styles.historyTitle}>Riwayat Catatan</Text>
        {loading ? (
          <ActivityIndicator color={colors.primary} style={{ marginTop: 20 }} />
        ) : logs.length === 0 ? (
          <Text style={styles.emptyText}>Belum ada catatan</Text>
        ) : (
          logs.map((log) => (
            <View key={log.id} style={styles.logItem} testID={`log-${log.id}`}>
              <View style={[styles.logColorDot, { backgroundColor: colors.bloodColors[log.color as keyof typeof colors.bloodColors] }]} />
              <View style={{ flex: 1 }}>
                <Text style={styles.logDate}>
                  {format(new Date(log.start_time), 'd MMM yyyy HH:mm', { locale: localeId })}
                </Text>
                <Text style={styles.logMeta}>
                  {bloodColorLabel[log.color]} • {log.event_type}
                  {log.end_time ? ` • selesai ${format(new Date(log.end_time), 'd MMM HH:mm', { locale: localeId })}` : ' • masih aktif'}
                </Text>
                {log.note && <Text style={styles.logNote}>"{log.note}"</Text>}
              </View>
              <TouchableOpacity onPress={() => handleDelete(log.id)} testID={`delete-${log.id}`}>
                <Ionicons name="trash-outline" size={18} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>
          ))
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  scroll: { padding: 20, paddingBottom: 40 },
  title: { fontSize: 26, fontWeight: '600', color: colors.text },
  subtitle: { fontSize: 13, color: colors.textSecondary, marginTop: 4, marginBottom: 20 },

  card: {
    backgroundColor: colors.surface, borderRadius: 24, padding: 20,
    borderWidth: 1, borderColor: colors.border,
  },
  section: { fontSize: 13, fontWeight: '600', color: colors.text, marginTop: 16, marginBottom: 10 },
  hint: { fontSize: 11, color: colors.textSecondary, fontStyle: 'italic', marginTop: 8 },

  eventRow: { flexDirection: 'row', gap: 8 },
  eventChip: {
    flex: 1, paddingVertical: 10, alignItems: 'center', borderRadius: 20,
    borderWidth: 1, borderColor: colors.border, backgroundColor: colors.background,
  },
  eventChipActive: { backgroundColor: colors.primaryLight, borderColor: colors.primary },
  eventChipText: { fontSize: 13, color: colors.textSecondary },
  eventChipTextActive: { color: colors.primaryDark, fontWeight: '600' },

  colorRow: { flexDirection: 'row', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 },
  colorChip: { alignItems: 'center', width: '18%' },
  colorCircle: {
    width: 44, height: 44, borderRadius: 22,
    borderWidth: 2, borderColor: 'transparent',
  },
  colorCircleActive: { borderColor: colors.primary, transform: [{ scale: 1.08 }] },
  colorLabel: { fontSize: 11, color: colors.textSecondary, marginTop: 6, textAlign: 'center' },
  colorLabelActive: { color: colors.primaryDark, fontWeight: '600' },

  input: {
    backgroundColor: colors.background, borderRadius: 14,
    paddingHorizontal: 14, paddingVertical: 12,
    fontSize: 14, color: colors.text,
    borderWidth: 1, borderColor: colors.border,
  },

  startButton: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center',
    backgroundColor: colors.primary, paddingVertical: 16, borderRadius: 28,
    gap: 10, marginTop: 24,
  },
  startButtonText: { color: '#fff', fontSize: 15, fontWeight: '600' },

  activeCard: {
    backgroundColor: '#FFF5F7', borderRadius: 24, padding: 20,
    borderWidth: 2, borderColor: colors.status.HAID,
  },
  activeBadge: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  activeDot: { width: 10, height: 10, borderRadius: 5 },
  activeBadgeText: { fontSize: 13, fontWeight: '700', color: colors.status.HAID, letterSpacing: 1, textTransform: 'uppercase' },
  activeMeta: { fontSize: 13, color: colors.text, marginTop: 8 },
  stopButton: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center',
    backgroundColor: colors.status.HAID, paddingVertical: 14, borderRadius: 24,
    gap: 8, marginTop: 16,
  },
  stopButtonText: { color: '#fff', fontSize: 15, fontWeight: '600' },

  historyTitle: { fontSize: 16, fontWeight: '600', color: colors.text, marginTop: 28, marginBottom: 12 },
  emptyText: { color: colors.textSecondary, fontStyle: 'italic', textAlign: 'center', marginTop: 16 },
  logItem: {
    flexDirection: 'row', alignItems: 'center',
    backgroundColor: colors.surface, padding: 14, borderRadius: 16,
    marginBottom: 8, gap: 12,
    borderWidth: 1, borderColor: colors.border,
  },
  logColorDot: { width: 14, height: 14, borderRadius: 7 },
  logDate: { fontSize: 13, fontWeight: '600', color: colors.text },
  logMeta: { fontSize: 11, color: colors.textSecondary, marginTop: 2 },
  logNote: { fontSize: 11, color: colors.textSecondary, marginTop: 4, fontStyle: 'italic' },
});
