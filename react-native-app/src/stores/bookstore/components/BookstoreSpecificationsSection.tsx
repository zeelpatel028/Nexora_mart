import React from 'react';
import { View, Text, StyleSheet, TextInput } from 'react-native';
import { useTheme } from '../hooks/useTheme';
import { BookstoreSpecifications } from '../utils/storeTypes';
import { CommonFormCard } from './product-form/CommonFormCard';
import { CommonDropdown } from './product-form/CommonDropdown';
import { BOOK_CATEGORY_OPTIONS, BINDING_OPTIONS, LANGUAGE_OPTIONS } from '../utils/storeConstants';

interface Props {
  specifications: BookstoreSpecifications;
  onChange: (updated: Partial<BookstoreSpecifications>) => void;
  errors?: Record<string, string>;
}

export const BookstoreSpecificationsSection: React.FC<Props> = ({
  specifications,
  onChange,
  errors = {},
}) => {
  const { colors, brandColors } = useTheme();
  return (
    <CommonFormCard
      title="Book & Stationery Specifications"
      subtitle="Author, publisher, ISBN, binding, edition, and language details"
      icon="book-outline"
    >
      <View style={styles.row}>
        <View style={styles.col}>
          <Text style={[styles.label, { color: colors.textSecondary }]}>Category</Text>
          <CommonDropdown
            options={BOOK_CATEGORY_OPTIONS}
            selectedValue={specifications.bookCategory}
            onSelect={(val) => onChange({ bookCategory: val })}
          />
        </View>
        <View style={styles.col}>
          <Text style={[styles.label, { color: colors.textSecondary }]}>Binding</Text>
          <CommonDropdown
            options={BINDING_OPTIONS}
            selectedValue={specifications.binding || 'Paperback'}
            onSelect={(val) => onChange({ binding: val })}
          />
        </View>
      </View>

      <View style={styles.row}>
        <View style={styles.col}>
          <Text style={[styles.label, { color: colors.textSecondary }]}>
            Author / Brand <Text style={{ color: brandColors.error }}>*</Text>
          </Text>
          <TextInput
            style={[styles.input, { backgroundColor: colors.surface, borderColor: errors.author ? brandColors.error : colors.border, color: colors.textPrimary }]}
            placeholder="e.g. R.K. Narayan, NCERT"
            placeholderTextColor={colors.textMuted}
            value={specifications.author}
            onChangeText={(val) => onChange({ author: val })}
          />
        </View>
        <View style={styles.col}>
          <Text style={[styles.label, { color: colors.textSecondary }]}>
            Publisher <Text style={{ color: brandColors.error }}>*</Text>
          </Text>
          <TextInput
            style={[styles.input, { backgroundColor: colors.surface, borderColor: errors.publisher ? brandColors.error : colors.border, color: colors.textPrimary }]}
            placeholder="e.g. Penguin, Oxford"
            placeholderTextColor={colors.textMuted}
            value={specifications.publisher}
            onChangeText={(val) => onChange({ publisher: val })}
          />
        </View>
      </View>

      <View style={styles.row}>
        <View style={styles.col}>
          <Text style={[styles.label, { color: colors.textSecondary }]}>ISBN / Catalog Code</Text>
          <TextInput
            style={[styles.input, { backgroundColor: colors.surface, borderColor: colors.border, color: colors.textPrimary }]}
            placeholder="978-0-14-344229-5"
            placeholderTextColor={colors.textMuted}
            value={specifications.isbn || ''}
            onChangeText={(val) => onChange({ isbn: val })}
          />
        </View>
        <View style={styles.col}>
          <Text style={[styles.label, { color: colors.textSecondary }]}>Language</Text>
          <CommonDropdown
            options={LANGUAGE_OPTIONS}
            selectedValue={specifications.language || 'English'}
            onSelect={(val) => onChange({ language: val })}
          />
        </View>
      </View>

      <View style={styles.row}>
        <View style={styles.col}>
          <Text style={[styles.label, { color: colors.textSecondary }]}>Edition</Text>
          <TextInput
            style={[styles.input, { backgroundColor: colors.surface, borderColor: colors.border, color: colors.textPrimary }]}
            placeholder="e.g. 2026 Revised"
            placeholderTextColor={colors.textMuted}
            value={specifications.edition || ''}
            onChangeText={(val) => onChange({ edition: val })}
          />
        </View>
        <View style={styles.col}>
          <Text style={[styles.label, { color: colors.textSecondary }]}>Publication Year</Text>
          <TextInput
            style={[styles.input, { backgroundColor: colors.surface, borderColor: colors.border, color: colors.textPrimary }]}
            placeholder="e.g. 2025"
            placeholderTextColor={colors.textMuted}
            keyboardType="numeric"
            value={specifications.publicationYear || ''}
            onChangeText={(val) => onChange({ publicationYear: val })}
          />
        </View>
      </View>
    </CommonFormCard>
  );
};

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: 12, marginBottom: 12 },
  col: { flex: 1 },
  label: { fontSize: 12, fontWeight: '600', marginBottom: 6 },
  input: { height: 44, borderWidth: 1, borderRadius: 10, paddingHorizontal: 12, fontSize: 14 },
});
