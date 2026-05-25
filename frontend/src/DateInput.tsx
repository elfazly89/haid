import React, { useState } from 'react';
import { TouchableOpacity, Text, StyleSheet, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import DatePickerModal from './DatePickerModal';
import { colors } from './theme';

type Props = {
  value?: string; // YYYY-MM-DD
  placeholder?: string;
  onChange: (date: string) => void;
  maxDate?: Date;
  minDate?: Date;
  testID?: string;
  title?: string;
};

export default function DateInput({
  value, placeholder = 'Pilih tanggal', onChange, maxDate, minDate, testID, title,
}: Props) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <TouchableOpacity
        testID={testID}
        style={styles.input}
        onPress={() => setOpen(true)}
        activeOpacity={0.7}
      >
        <Ionicons name="calendar-outline" size={18} color={colors.primary} />
        <Text style={[styles.text, !value && styles.placeholder]}>
          {value || placeholder}
        </Text>
        <View style={{ flex: 1 }} />
        {value ? (
          <TouchableOpacity onPress={() => onChange('')} hitSlop={8}>
            <Ionicons name="close-circle" size={16} color={colors.textSecondary} />
          </TouchableOpacity>
        ) : null}
      </TouchableOpacity>
      <DatePickerModal
        visible={open}
        initialDate={value}
        onClose={() => setOpen(false)}
        onSelect={onChange}
        maxDate={maxDate}
        minDate={minDate}
        title={title}
      />
    </>
  );
}

const styles = StyleSheet.create({
  input: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: colors.background,
    borderRadius: 14,
    paddingHorizontal: 14,
    paddingVertical: 13,
    borderWidth: 1,
    borderColor: colors.border,
  },
  text: { fontSize: 14, color: colors.text },
  placeholder: { color: colors.textSecondary },
});
