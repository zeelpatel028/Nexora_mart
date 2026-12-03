import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  Modal,
  TextInput,
  TouchableOpacity,
  KeyboardAvoidingView,
  Platform,
  Share,
} from 'react-native';
import { useTheme } from '../../grocery/grocery_components/hooks/useTheme';
import { useToast } from '../common/ToastProvider';
import AppButton from '../../grocery/grocery_components/components/common/AppButton';
import AppIcon from '../../grocery/grocery_components/components/icons/AppIcon';
import { openWhatsAppChat } from '../../utils/whatsappShare';

interface Props {
  visible: boolean;
  onClose: () => void;
  partyName: string;
  partyType: 'customer' | 'supplier';
  phone?: string | null;
  initialMessage: string;
}

export const WhatsAppStatementModal: React.FC<Props> = ({
  visible,
  onClose,
  partyName,
  partyType,
  phone,
  initialMessage,
}) => {
  const { colors, isDark } = useTheme();
  const { showToast } = useToast();

  const [draftPhone, setDraftPhone] = useState(phone || '');
  const [message, setMessage] = useState(initialMessage);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    if (visible) {
      setDraftPhone(phone || '');
      setMessage(initialMessage);
    }
  }, [visible, phone, initialMessage]);

  const handleOpenWhatsApp = async () => {
    if (!message.trim()) {
      showToast('Statement message cannot be empty.', 'error');
      return;
    }
    setSending(true);
    try {
      const result = await openWhatsAppChat(draftPhone, message.trim());
      if (!result.ok) {
        showToast(result.error || 'Could not open WhatsApp.', 'error');
        return;
      }
      onClose();
      showToast('Opening WhatsApp chat with prefilled statement...', 'info', 2200);
    } finally {
      setSending(false);
    }
  };

  const handleShareOther = async () => {
    if (!message.trim()) {
      showToast('Statement message cannot be empty.', 'error');
      return;
    }
    try {
      await Share.share({
        message: message.trim(),
        title: `${partyName} Statement`,
      });
    } catch (err: any) {
      showToast(err?.message || 'Could not open share dialog.', 'error');
    }
  };

  return (
    <Modal
      visible={visible}
      transparent
      animationType="slide"
      onRequestClose={onClose}
    >
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        style={styles.overlay}
      >
        <View style={[styles.sheet, { backgroundColor: colors.card }]}>
          <View style={styles.header}>
            <View style={{ flex: 1 }}>
              <Text style={[styles.title, { color: colors.textPrimary }]}>
                WhatsApp {partyType === 'customer' ? 'Customer' : 'Supplier'} Statement
              </Text>
              <Text style={[styles.subtitle, { color: colors.textSecondary }]}>
                Review or edit message before opening WhatsApp
              </Text>
            </View>
            <TouchableOpacity onPress={onClose} style={styles.closeBtn}>
              <AppIcon name="X" size={20} color={colors.textSecondary} />
            </TouchableOpacity>
          </View>

          {/* Phone input synced from backend, editable if missing */}
          <View style={styles.fieldGroup}>
            <Text style={[styles.label, { color: colors.textSecondary }]}>
              WhatsApp Number ({partyName})
            </Text>
            <View
              style={[
                styles.phoneBox,
                {
                  backgroundColor: isDark ? '#1E293B' : '#FFFBF7',
                  borderColor: isDark ? '#334155' : '#FED7AA',
                },
              ]}
            >
              <AppIcon name="Phone" size={16} color="#F57C00" />
              <TextInput
                style={[styles.phoneInput, { color: colors.textPrimary }]}
                placeholder="Enter 10-digit WhatsApp number"
                placeholderTextColor={colors.textMuted}
                keyboardType="phone-pad"
                value={draftPhone}
                onChangeText={setDraftPhone}
              />
            </View>
          </View>

          {/* Editable Statement Preview */}
          <View style={styles.fieldGroup}>
            <View style={styles.msgHeaderRow}>
              <Text style={[styles.label, { color: colors.textSecondary }]}>
                Editable Statement Message
              </Text>
              <TouchableOpacity onPress={() => setMessage(initialMessage)}>
                <Text style={styles.resetLink}>Reset</Text>
              </TouchableOpacity>
            </View>
            <TextInput
              style={[
                styles.messageInput,
                {
                  color: colors.textPrimary,
                  backgroundColor: isDark ? '#0F172A' : '#F8FAFC',
                  borderColor: isDark ? '#334155' : '#CBD5E1',
                },
              ]}
              multiline
              textAlignVertical="top"
              value={message}
              onChangeText={setMessage}
            />
          </View>

          <View style={styles.actions}>
            <AppButton
              title="Other Apps"
              variant="outline"
              onPress={handleShareOther}
              icon={<AppIcon name="Share2" size={16} color="#F57C00" />}
              style={{ flex: 0.9 }}
            />
            <AppButton
              title="Open WhatsApp"
              variant="primary"
              loading={sending}
              onPress={handleOpenWhatsApp}
              icon={<AppIcon name="Share2" size={16} color="#FFFFFF" />}
              style={[styles.waBtn, { flex: 1.5 }]}
            />
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
};

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.58)',
    justifyContent: 'flex-end',
  },
  sheet: {
    borderTopLeftRadius: 22,
    borderTopRightRadius: 22,
    padding: 18,
    maxHeight: '90%',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 14,
  },
  title: {
    fontSize: 17,
    fontWeight: '800',
  },
  subtitle: {
    fontSize: 12,
    marginTop: 2,
  },
  closeBtn: {
    padding: 6,
  },
  fieldGroup: {
    marginBottom: 12,
  },
  label: {
    fontSize: 12,
    fontWeight: '700',
    marginBottom: 6,
  },
  phoneBox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    borderWidth: 1,
    borderRadius: 12,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  phoneInput: {
    flex: 1,
    fontSize: 14,
    fontWeight: '600',
    paddingVertical: 2,
  },
  msgHeaderRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 6,
  },
  resetLink: {
    fontSize: 12,
    fontWeight: '700',
    color: '#F57C00',
  },
  messageInput: {
    borderWidth: 1,
    borderRadius: 12,
    padding: 12,
    minHeight: 190,
    maxHeight: 260,
    fontSize: 13,
    lineHeight: 19,
  },
  actions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 6,
  },
  waBtn: {
    backgroundColor: '#16A34A',
  },
});

export default WhatsAppStatementModal;
