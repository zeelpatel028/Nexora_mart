import React from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import AppIcon, { IconName } from '../../grocery/grocery_components/components/icons/AppIcon';

interface PartyActionBarProps {
  onCall: () => void;
  onStatement: () => void;
  onPayment: () => void;
  paymentLabel: string;
  hasPhone?: boolean;
  isDark?: boolean;
  primaryColor?: string;
}

export const PartyActionBar: React.FC<PartyActionBarProps> = ({
  onCall,
  onStatement,
  onPayment,
  paymentLabel,
  hasPhone = true,
  isDark = false,
  primaryColor = '#F57C00',
}) => {
  const outlineBg = isDark ? '#1E293B' : '#FFFBF7';
  const outlineBorder = isDark ? '#475569' : '#FED7AA';
  const outlineText = isDark ? '#F8FAFC' : '#C2410C';

  return (
    <View style={styles.row}>
      <TouchableOpacity
        activeOpacity={0.8}
        onPress={onCall}
        style={[
          styles.btnOutline,
          {
            backgroundColor: outlineBg,
            borderColor: outlineBorder,
            opacity: hasPhone ? 1 : 0.7,
          },
        ]}
      >
        <View style={[styles.iconCircle, { backgroundColor: isDark ? '#3D240E' : '#FFF3E0' }]}>
          <AppIcon name="Phone" size={16} color={primaryColor} />
        </View>
        <Text numberOfLines={1} style={[styles.btnTextOutline, { color: outlineText }]}>
          Call
        </Text>
      </TouchableOpacity>

      <TouchableOpacity
        activeOpacity={0.8}
        onPress={onStatement}
        style={[
          styles.btnOutline,
          {
            backgroundColor: isDark ? '#14291E' : '#F0FDF4',
            borderColor: isDark ? '#166534' : '#BBF7D0',
          },
        ]}
      >
        <View style={[styles.iconCircle, { backgroundColor: isDark ? '#14532D' : '#DCFCE7' }]}>
          <AppIcon name={'Share2' as IconName} size={16} color="#16A34A" />
        </View>
        <Text
          numberOfLines={1}
          style={[styles.btnTextOutline, { color: isDark ? '#86EFAC' : '#15803D' }]}
        >
          Statement
        </Text>
      </TouchableOpacity>

      <TouchableOpacity
        activeOpacity={0.85}
        onPress={onPayment}
        style={[styles.btnPrimary, { backgroundColor: primaryColor }]}
      >
        <View style={[styles.iconCircle, { backgroundColor: 'rgba(255,255,255,0.22)' }]}>
          <AppIcon name="rupee" size={16} color="#FFFFFF" />
        </View>
        <Text numberOfLines={1} style={styles.btnTextPrimary}>
          {paymentLabel}
        </Text>
      </TouchableOpacity>
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'stretch',
    gap: 8,
    marginTop: 14,
    paddingTop: 14,
    borderTopWidth: 1,
    borderTopColor: '#F1F5F9',
  },
  btnOutline: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
    paddingHorizontal: 6,
    borderRadius: 12,
    borderWidth: 1,
    gap: 5,
  },
  btnPrimary: {
    flex: 1.25,
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
    paddingHorizontal: 8,
    borderRadius: 12,
    gap: 5,
    elevation: 1,
  },
  iconCircle: {
    width: 30,
    height: 30,
    borderRadius: 9,
    alignItems: 'center',
    justifyContent: 'center',
  },
  btnTextOutline: {
    fontSize: 12,
    fontWeight: '700',
  },
  btnTextPrimary: {
    fontSize: 12,
    fontWeight: '800',
    color: '#FFFFFF',
  },
});

export default PartyActionBar;
