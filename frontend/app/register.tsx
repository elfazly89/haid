import React, { useState } from 'react';
import {
  View, Text, TextInput, TouchableOpacity, StyleSheet, ScrollView,
  KeyboardAvoidingView, Platform, Alert, ActivityIndicator,
} from 'react-native';
import { useRouter } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '../src/auth';
import { colors } from '../src/theme';
import DateInput from '../src/DateInput';

export default function RegisterScreen() {
  const router = useRouter();
  const { signUp } = useAuth();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [birthDate, setBirthDate] = useState(''); // YYYY-MM-DD
  const [kebiasaan, setKebiasaan] = useState('7');
  const [hasPrev, setHasPrev] = useState(false);
  const [prevStart, setPrevStart] = useState('');
  const [prevEnd, setPrevEnd] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleRegister = async () => {
    if (!fullName.trim() || !email.trim() || !password.trim()) {
      Alert.alert('Lengkapi data', 'Nama, email, dan password wajib diisi');
      return;
    }
    if (password.length < 6) {
      Alert.alert('Password lemah', 'Password minimal 6 karakter');
      return;
    }
    const k = parseInt(kebiasaan, 10);
    if (isNaN(k) || k < 1 || k > 15) {
      Alert.alert('Input tidak valid', 'Kebiasaan haid harus 1-15 hari');
      return;
    }
    if (birthDate && !/^\d{4}-\d{2}-\d{2}$/.test(birthDate)) {
      Alert.alert('Format salah', 'Tanggal lahir harus YYYY-MM-DD');
      return;
    }
    let previousPeriods: { start: string; end: string }[] | undefined;
    if (hasPrev) {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(prevStart) || !/^\d{4}-\d{2}-\d{2}$/.test(prevEnd)) {
        Alert.alert('Format salah', 'Tanggal riwayat haid harus YYYY-MM-DD');
        return;
      }
      if (new Date(prevEnd) < new Date(prevStart)) {
        Alert.alert('Input tidak valid', 'Tanggal selesai harus setelah tanggal mulai');
        return;
      }
      previousPeriods = [{ start: prevStart, end: prevEnd }];
    }
    setSubmitting(true);
    try {
      await signUp({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        birth_date: birthDate || undefined,
        kebiasaan_haid_hari: k,
        previous_haid_periods: previousPeriods,
      });
      router.replace('/(tabs)');
    } catch (err: any) {
      Alert.alert('Gagal mendaftar', err?.response?.data?.detail || 'Terjadi kesalahan');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <Text style={styles.title}>Buat Akun</Text>
          <Text style={styles.subtitle}>Mulai catat siklus dengan tenang & sesuai syariat</Text>

          <View style={styles.card}>
            <Text style={styles.label}>Nama Lengkap</Text>
            <TextInput
              testID="register-name-input"
              style={styles.input}
              placeholder="Nama lengkap"
              placeholderTextColor={colors.textSecondary}
              value={fullName}
              onChangeText={setFullName}
            />

            <Text style={styles.label}>Email</Text>
            <TextInput
              testID="register-email-input"
              style={styles.input}
              placeholder="email@contoh.com"
              placeholderTextColor={colors.textSecondary}
              keyboardType="email-address"
              autoCapitalize="none"
              value={email}
              onChangeText={setEmail}
            />

            <Text style={styles.label}>Password (min 6 karakter)</Text>
            <TextInput
              testID="register-password-input"
              style={styles.input}
              placeholder="••••••••"
              placeholderTextColor={colors.textSecondary}
              secureTextEntry
              value={password}
              onChangeText={setPassword}
            />

            <Text style={styles.label}>Tanggal Lahir (opsional)</Text>
            <DateInput
              testID="register-birthdate-input"
              value={birthDate}
              onChange={setBirthDate}
              placeholder="Pilih tanggal lahir"
              maxDate={new Date()}
              title="Tanggal Lahir"
            />
            <Text style={styles.hint}>Untuk memvalidasi usia minimal haid: genap 9 tahun Hijriyah dikurangi 15 hari (kurang dari 16 hari). (Teks menunggu persetujuan ustadz/ustadzah.)</Text>

            <Text style={styles.label}>Kebiasaan Haid (hari)</Text>
            <TextInput
              testID="register-kebiasaan-input"
              style={styles.input}
              placeholder="7"
              placeholderTextColor={colors.textSecondary}
              keyboardType="number-pad"
              value={kebiasaan}
              onChangeText={setKebiasaan}
            />
            <Text style={styles.hint}>Rata-rata durasi haid Anda biasanya (1-15)</Text>

            {/* Previous haid history */}
            <View style={styles.histDivider} />
            <View style={styles.histToggleRow}>
              <View style={{ flex: 1 }}>
                <Text style={styles.histTitle}>Sudah pernah haid sebelumnya?</Text>
                <Text style={styles.hint}>Catat siklus haid terakhir agar perhitungan lebih akurat (opsional)</Text>
              </View>
              <TouchableOpacity
                testID="register-toggle-prev"
                style={[styles.toggle, hasPrev && styles.toggleOn]}
                onPress={() => setHasPrev(!hasPrev)}
              >
                <View style={[styles.toggleKnob, hasPrev && styles.toggleKnobOn]} />
              </TouchableOpacity>
            </View>

            {hasPrev && (
              <View testID="register-prev-form" style={styles.histBox}>
                <Text style={styles.label}>Tanggal Mulai Haid Terakhir</Text>
                <DateInput
                  testID="register-prev-start"
                  value={prevStart}
                  onChange={setPrevStart}
                  placeholder="Pilih tanggal mulai"
                  maxDate={new Date()}
                  title="Mulai Haid Terakhir"
                />
                <Text style={styles.label}>Tanggal Selesai Haid Terakhir</Text>
                <DateInput
                  testID="register-prev-end"
                  value={prevEnd}
                  onChange={setPrevEnd}
                  placeholder="Pilih tanggal selesai"
                  maxDate={new Date()}
                  title="Selesai Haid Terakhir"
                />
                <Text style={styles.hint}>
                  Anda bisa menambah lebih banyak riwayat di menu Profil setelah daftar.
                </Text>
              </View>
            )}

            <TouchableOpacity
              testID="register-submit-button"
              style={[styles.primaryButton, submitting && styles.btnDisabled]}
              onPress={handleRegister}
              disabled={submitting}
            >
              {submitting ? (
                <ActivityIndicator color="#fff" />
              ) : (
                <Text style={styles.primaryButtonText}>Daftar</Text>
              )}
            </TouchableOpacity>

            <TouchableOpacity
              testID="register-go-login"
              onPress={() => router.push('/login')}
              style={styles.footerLink}
            >
              <Text style={styles.footerText}>
                Sudah punya akun? <Text style={styles.linkBold}>Masuk</Text>
              </Text>
            </TouchableOpacity>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  scroll: { flexGrow: 1, padding: 24 },
  title: { fontSize: 26, fontWeight: '600', color: colors.text, marginTop: 16 },
  subtitle: { fontSize: 14, color: colors.textSecondary, marginTop: 6, marginBottom: 20 },
  card: {
    backgroundColor: colors.surface, borderRadius: 24, padding: 20,
    borderWidth: 1, borderColor: colors.border,
    shadowColor: colors.shadow, shadowOpacity: 1, shadowRadius: 30,
    shadowOffset: { width: 0, height: 8 }, elevation: 4,
  },
  label: { fontSize: 13, fontWeight: '500', color: colors.textSecondary, marginBottom: 6, marginTop: 14 },
  hint: { fontSize: 11, color: colors.textSecondary, marginTop: 4, fontStyle: 'italic' },
  input: {
    backgroundColor: colors.background, borderRadius: 16,
    paddingHorizontal: 16, paddingVertical: 14,
    fontSize: 15, color: colors.text,
    borderWidth: 1, borderColor: colors.border,
  },
  primaryButton: {
    backgroundColor: colors.primary, borderRadius: 28,
    paddingVertical: 16, alignItems: 'center', marginTop: 24,
  },
  btnDisabled: { opacity: 0.6 },
  primaryButtonText: { color: '#fff', fontSize: 16, fontWeight: '600' },
  footerLink: { marginTop: 16, alignItems: 'center' },
  footerText: { fontSize: 14, color: colors.textSecondary },
  linkBold: { color: colors.primary, fontWeight: '600' },
  histDivider: { height: 1, backgroundColor: colors.border, marginTop: 22, marginBottom: 4 },
  histToggleRow: { flexDirection: 'row', alignItems: 'center', marginTop: 14 },
  histTitle: { fontSize: 14, fontWeight: '600', color: colors.text, marginBottom: 2 },
  toggle: {
    width: 46, height: 26, borderRadius: 13, backgroundColor: colors.border,
    padding: 2, justifyContent: 'center',
  },
  toggleOn: { backgroundColor: colors.primary },
  toggleKnob: {
    width: 22, height: 22, borderRadius: 11, backgroundColor: '#fff',
  },
  toggleKnobOn: { alignSelf: 'flex-end' },
  histBox: {
    backgroundColor: colors.primaryLight + '30',
    borderRadius: 16, padding: 14, marginTop: 12,
  },
});
