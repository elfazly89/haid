import React, { useState } from 'react';
import {
  View, Text, StyleSheet, ScrollView, TextInput, TouchableOpacity, Alert,
  ActivityIndicator, Platform,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../src/auth';
import type { PreviousHaidPeriod } from '../../src/auth';
import { colors } from '../../src/theme';
import DateInput from '../../src/DateInput';
import HeaderBack from '../../src/HeaderBack';
import IngatanAdatForm from '../../src/IngatanAdatForm';
import { INGATAN_BAWAAN, IngatanAdat, MENUNGGU_USTADZAH, alasanPenolakan, rapikanIngatan } from '../../src/fiqhTypes';

/** Alert.alert tidak tampil di web. */
function beriTahu(judul: string, pesan: string) {
  if (Platform.OS === 'web') window.alert(`${judul}: ${pesan}`);
  else Alert.alert(judul, pesan);
}

export default function ProfilScreen() {
  const { user, signOut, updateProfile } = useAuth();
  const router = useRouter();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [birthDate, setBirthDate] = useState(user?.birth_date || '');
  const [kebiasaan, setKebiasaan] = useState(String(user?.kebiasaan_haid_hari || 7));
  const [prevList, setPrevList] = useState<PreviousHaidPeriod[]>(user?.previous_haid_periods || []);
  const [newStart, setNewStart] = useState('');
  const [newEnd, setNewEnd] = useState('');
  const [ingatan, setIngatan] = useState<IngatanAdat>(user?.ingatan_adat || INGATAN_BAWAAN);
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    const k = parseInt(kebiasaan, 10);
    if (isNaN(k) || k < 1 || k > 15) {
      Alert.alert('Input tidak valid', 'Kebiasaan haid harus 1-15 hari');
      return;
    }
    if (birthDate && !/^\d{4}-\d{2}-\d{2}$/.test(birthDate)) {
      Alert.alert('Format salah', 'Tanggal lahir harus YYYY-MM-DD');
      return;
    }
    setSaving(true);
    try {
      await updateProfile({
        full_name: fullName,
        birth_date: birthDate || undefined,
        kebiasaan_haid_hari: k,
        previous_haid_periods: prevList,
        ingatan_adat: rapikanIngatan(ingatan),
      } as any);
      beriTahu('Tersimpan', 'Profil berhasil diperbarui');
    } catch (e: any) {
      beriTahu('Gagal', alasanPenolakan(e) || 'Gagal menyimpan. Periksa koneksi lalu coba lagi.');
    } finally {
      setSaving(false);
    }
  };

  const addPrevPeriod = () => {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(newStart) || !/^\d{4}-\d{2}-\d{2}$/.test(newEnd)) {
      Alert.alert('Format salah', 'Gunakan format YYYY-MM-DD');
      return;
    }
    if (new Date(newEnd) < new Date(newStart)) {
      Alert.alert('Input tidak valid', 'Tanggal selesai harus setelah tanggal mulai');
      return;
    }
    setPrevList([...prevList, { start: newStart, end: newEnd }]);
    setNewStart('');
    setNewEnd('');
  };

  const removePrevPeriod = (idx: number) => {
    setPrevList(prevList.filter((_, i) => i !== idx));
  };

  const handleLogout = () => {
    Alert.alert('Keluar?', 'Anda akan keluar dari akun.', [
      { text: 'Batal', style: 'cancel' },
      {
        text: 'Keluar', style: 'destructive', onPress: async () => {
          await signOut();
          router.replace('/login');
        }
      },
    ]);
  };

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <HeaderBack title="Profil Pengguna" subtitle="Atur data akun & siklus Anda" />
      <ScrollView contentContainerStyle={styles.scroll}>

        <View style={styles.avatarCard}>
          <View style={styles.avatar}>
            <Ionicons name="person" size={32} color={colors.primaryDark} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={styles.avatarName}>{user?.full_name}</Text>
            <Text style={styles.avatarEmail}>{user?.email}</Text>
          </View>
        </View>

        <View style={styles.card}>
          <Text style={styles.section}>Edit Profil</Text>

          <Text style={styles.label}>Nama Lengkap</Text>
          <TextInput
            testID="profil-name-input"
            style={styles.input}
            value={fullName}
            onChangeText={setFullName}
          />

          <Text style={styles.label}>Tanggal Lahir</Text>
          <DateInput
            testID="profil-birth-input"
            value={birthDate}
            onChange={setBirthDate}
            placeholder="Pilih tanggal lahir"
            maxDate={new Date()}
            title="Tanggal Lahir"
          />
          <Text style={styles.hint}>
            Untuk memvalidasi usia minimal haid: genap 9 tahun Hijriyah dikurangi 15 hari (kurang dari 16 hari).{MENUNGGU_USTADZAH}
          </Text>

          <Text style={styles.label}>Kebiasaan Haid (hari)</Text>
          <TextInput
            testID="profil-kebiasaan-input"
            style={styles.input}
            keyboardType="number-pad"
            value={kebiasaan}
            onChangeText={setKebiasaan}
          />
          <Text style={styles.hint}>
            Digunakan untuk kasus Mu'tadah Ghairu Mumayyizah saat darah lewat 15 hari.
          </Text>

          <IngatanAdatForm value={ingatan} onChange={setIngatan} testIDPrefix="profil-ingatan" />

          <TouchableOpacity
            testID="profil-save-button"
            style={[styles.saveButton, saving && { opacity: 0.6 }]}
            onPress={handleSave}
            disabled={saving}
          >
            {saving ? (
              <ActivityIndicator color="#fff" />
            ) : (
              <Text style={styles.saveButtonText}>Simpan Perubahan</Text>
            )}
          </TouchableOpacity>
        </View>

        {/* Riwayat Haid Sebelumnya */}
        <View style={styles.card} testID="riwayat-haid-section">
          <View style={styles.histHeader}>
            <Ionicons name="time" size={20} color={colors.primaryDark} />
            <Text style={[styles.section, { marginBottom: 0, marginLeft: 8 }]}>
              Riwayat Haid Sebelumnya
            </Text>
          </View>
          <Text style={styles.hint}>
            Catat siklus haid yang sudah terjadi (sebelum pakai aplikasi) untuk perhitungan kebiasaan yang lebih akurat.
          </Text>

          {prevList.length === 0 ? (
            <Text style={styles.emptyHist}>Belum ada riwayat tercatat.</Text>
          ) : (
            prevList.map((p, idx) => (
              <View key={idx} style={styles.histItem} testID={`prev-${idx}`}>
                <Ionicons name="ellipse" size={10} color={colors.status.HAID} />
                <Text style={styles.histText}>
                  {p.start} → {p.end}
                </Text>
                <TouchableOpacity
                  testID={`remove-prev-${idx}`}
                  onPress={() => removePrevPeriod(idx)}
                >
                  <Ionicons name="close-circle" size={18} color={colors.textSecondary} />
                </TouchableOpacity>
              </View>
            ))
          )}

          <Text style={styles.label}>Tambah Riwayat (Tanggal Mulai)</Text>
          <DateInput
            testID="new-prev-start"
            value={newStart}
            onChange={setNewStart}
            placeholder="Pilih tanggal mulai"
            maxDate={new Date()}
            title="Tanggal Mulai Haid"
          />
          <Text style={styles.label}>Tanggal Selesai</Text>
          <DateInput
            testID="new-prev-end"
            value={newEnd}
            onChange={setNewEnd}
            placeholder="Pilih tanggal selesai"
            maxDate={new Date()}
            title="Tanggal Selesai Haid"
          />
          <TouchableOpacity
            testID="add-prev-button"
            style={styles.addButton}
            onPress={addPrevPeriod}
          >
            <Ionicons name="add" size={18} color={colors.primary} />
            <Text style={styles.addButtonText}>Tambah Riwayat</Text>
          </TouchableOpacity>
          <Text style={styles.hint}>
            Tekan "Simpan Perubahan" di atas setelah selesai menambah/menghapus riwayat.
          </Text>
        </View>

        <View style={styles.infoBox}>
          <Text style={styles.infoTitle}>📿 Tentang Aplikasi</Text>
          <Text style={styles.infoText}>
            Muslimah Cycle adalah aplikasi pencatat & analisa darah wanita berdasarkan kaidah Madzhab Syafi'i.
            Engine otomatis menentukan status (Haid/Suci/Nifas/Istihadhoh) dengan Qaul Sahab dan klasifikasi Mustahadhah.
          </Text>
          <Text style={styles.infoText}>
            Aplikasi ini bersifat panduan, bukan fatwa. Konsultasikan ke ahli fikih untuk kasus spesifik.
          </Text>
        </View>

        <TouchableOpacity
          testID="logout-button"
          style={styles.logoutButton}
          onPress={handleLogout}
        >
          <Ionicons name="log-out-outline" size={20} color={colors.danger} />
          <Text style={styles.logoutText}>Keluar Akun</Text>
        </TouchableOpacity>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  scroll: { padding: 20, paddingBottom: 40 },
  title: { fontSize: 26, fontWeight: '600', color: colors.text },
  subtitle: { fontSize: 13, color: colors.textSecondary, marginTop: 4, marginBottom: 20 },

  avatarCard: {
    flexDirection: 'row', alignItems: 'center', gap: 14,
    backgroundColor: colors.surface, padding: 16, borderRadius: 20,
    borderWidth: 1, borderColor: colors.border, marginBottom: 16,
  },
  avatar: {
    width: 56, height: 56, borderRadius: 28,
    backgroundColor: colors.primaryLight,
    alignItems: 'center', justifyContent: 'center',
  },
  avatarName: { fontSize: 16, fontWeight: '600', color: colors.text },
  avatarEmail: { fontSize: 12, color: colors.textSecondary, marginTop: 2 },

  card: {
    backgroundColor: colors.surface, borderRadius: 24, padding: 20,
    borderWidth: 1, borderColor: colors.border,
  },
  section: { fontSize: 15, fontWeight: '600', color: colors.text, marginBottom: 8 },
  label: { fontSize: 13, fontWeight: '500', color: colors.textSecondary, marginTop: 14, marginBottom: 6 },
  hint: { fontSize: 11, color: colors.textSecondary, marginTop: 4, fontStyle: 'italic' },
  input: {
    backgroundColor: colors.background, borderRadius: 14,
    paddingHorizontal: 14, paddingVertical: 12,
    fontSize: 14, color: colors.text,
    borderWidth: 1, borderColor: colors.border,
  },
  saveButton: {
    backgroundColor: colors.primary, paddingVertical: 14, borderRadius: 24,
    alignItems: 'center', marginTop: 22,
  },
  saveButtonText: { color: '#fff', fontSize: 15, fontWeight: '600' },

  infoBox: {
    backgroundColor: colors.primaryLight + '30', borderRadius: 18, padding: 16, marginTop: 16,
  },
  infoTitle: { fontSize: 14, fontWeight: '600', color: colors.primaryDark, marginBottom: 8 },
  infoText: { fontSize: 12, color: colors.text, lineHeight: 18, marginBottom: 6 },

  logoutButton: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center',
    gap: 8, paddingVertical: 14, marginTop: 20,
    borderRadius: 24, backgroundColor: '#FFF5F6',
    borderWidth: 1, borderColor: colors.danger + '40',
  },
  logoutText: { color: colors.danger, fontSize: 15, fontWeight: '600' },

  histHeader: { flexDirection: 'row', alignItems: 'center', marginBottom: 8 },
  emptyHist: {
    fontSize: 12, color: colors.textSecondary, fontStyle: 'italic',
    marginTop: 12, marginBottom: 4, textAlign: 'center',
  },
  histItem: {
    flexDirection: 'row', alignItems: 'center', gap: 10,
    backgroundColor: colors.background, padding: 12, borderRadius: 12,
    marginTop: 8, borderWidth: 1, borderColor: colors.border,
  },
  histText: { flex: 1, fontSize: 13, color: colors.text },
  addButton: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center',
    gap: 8, paddingVertical: 12, borderRadius: 16,
    borderWidth: 1, borderColor: colors.primary, marginTop: 14,
    backgroundColor: colors.primaryLight + '30',
  },
  addButtonText: { color: colors.primary, fontSize: 14, fontWeight: '600' },
});
