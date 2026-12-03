import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
  Alert,
  Modal,
  FlatList,
  useWindowDimensions,
  StatusBar,
  Image,
} from 'react-native';
import Svg, { Path, Circle, Defs, LinearGradient, Stop } from 'react-native-svg';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { RootStackParamList } from '../../navigation/types';
import { useAuth } from '../grocery_components/hooks/useAuth';
import { useScreenSystemBar, applySystemBarConfig } from '../grocery_components/utils/systemBar';
import {
  isValidEmail,
  isValidPhone,
  normalizeIndianPhone,
  validatePassword,
} from '../grocery_components/utils/validators';
import storeTypeService from '../grocery_components/services/storeTypeService';
import { StoreType } from '../../api/types';
import {
  UserIcon,
  MailIcon,
  PhoneIcon,
  LockIcon,
  EyeIcon,
  EyeOffIcon,
  ArrowLeftIcon,
  ArrowRightIcon,
  StoreIcon,
  ChevronDownIcon,
  CheckIcon,
  CloseIcon,
  AlertTriangleIcon,
} from '../grocery_components/components/branding/Icons';

type RegisterNavProp = NativeStackNavigationProp<RootStackParamList, 'Register'>;

const DEFAULT_STORE_TYPES: StoreType[] = [
  { id: 1, code: 'grocery', name: 'Grocery Store', description: 'Daily essentials, packaged food items, groceries, and staples.', is_active: true },
  { id: 2, code: 'clothing', name: 'Clothing Store', description: "Men's, women's, and kids' apparel, textiles, and fashion garments.", is_active: true },
  { id: 3, code: 'medical', name: 'Medical / Pharmacy Store', description: 'Pharmaceuticals, medicines, surgical supplies, and healthcare goods.', is_active: true },
  { id: 4, code: 'mobile_electronics', name: 'Mobile & Electronics Store', description: 'Smartphones, consumer appliances, computing devices, audio, and gadgets.', is_active: true },
  { id: 5, code: 'plastic', name: 'Plastic Store', description: 'Plastic housewares, containers, storage boxes, kitchen utilities, and polymer goods.', is_active: true },
  { id: 6, code: 'handloom', name: 'Handloom Store', description: 'Handloom textiles, traditional fabrics, sarees, artisanal weaves, and home furnishings.', is_active: true },
  { id: 7, code: 'furniture', name: 'Furniture Store', description: 'Home and office furniture, wooden decor, tables, chairs, and furnishings.', is_active: true },
  { id: 8, code: 'agro', name: 'Agro Store', description: 'Seeds, fertilizers, agricultural implements, farming equipment, and pesticides.', is_active: true },
];

// Wave header for Register screen
const WaveHeader: React.FC<{ width: number; height: number }> = ({ width, height }) => (
  <Svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ position: 'absolute', top: 0, left: 0 }}>
    <Defs>
      <LinearGradient id="orangeGradReg" x1="0%" y1="0%" x2="100%" y2="100%">
        <Stop offset="0%" stopColor="#FF6D00" stopOpacity="1" />
        <Stop offset="100%" stopColor="#E65100" stopOpacity="1" />
      </LinearGradient>
    </Defs>
    <Path
      d={`M0 0 L${width} 0 L${width} ${height * 0.70} Q${width * 0.75} ${height * 0.94} ${width * 0.5} ${height * 0.80} Q${width * 0.25} ${height * 0.65} 0 ${height * 0.86} Z`}
      fill="url(#orangeGradReg)"
    />
    <Circle cx={width * 0.88} cy={height * 0.22} r={height * 0.15} fill="rgba(255,255,255,0.08)" />
    <Circle cx={width * 0.1} cy={height * 0.14} r={height * 0.1} fill="rgba(255,255,255,0.07)" />
  </Svg>
);

export const RegisterScreen: React.FC = () => {
  const navigation = useNavigation<RegisterNavProp>();
  const { register } = useAuth();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();

  useScreenSystemBar({
    statusBg: '#FF6D00',
    statusLightIcons: true,
    navBg: '#FFFFFF',
    navLightIcons: false,
  });

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const [storeTypesList, setStoreTypesList] = useState<StoreType[]>(DEFAULT_STORE_TYPES);
  const [selectedStoreTypeObj, setSelectedStoreTypeObj] = useState<StoreType | null>(null);
  const [showStoreTypeModal, setShowStoreTypeModal] = useState(false);
  const [loadingTypes, setLoadingTypes] = useState(false);

  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [focusedField, setFocusedField] = useState<string | null>(null);

  useEffect(() => {
    applySystemBarConfig({
      statusBg: '#FF6D00',
      statusLightIcons: true,
      navBg: '#FFFFFF',
      navLightIcons: false,
      translucent: false,
    });
    let mounted = true;
    setLoadingTypes(true);
    storeTypeService
      .getStoreTypes(true)
      .then((types) => {
        if (mounted && Array.isArray(types) && types.length > 0) {
          setStoreTypesList(types);
        }
      })
      .catch(() => {})
      .finally(() => { if (mounted) setLoadingTypes(false); });
    return () => { mounted = false; };
  }, []);

  const validate = (): boolean => {
    if (!fullName.trim()) { setErrorMsg('Please enter your full name'); return false; }
    if (!email.trim()) { setErrorMsg('Please enter your email address'); return false; }
    if (!isValidEmail(email)) { setErrorMsg('Please enter a valid email address'); return false; }
    if (!phone.trim()) { setErrorMsg('Please enter your 10-digit Indian mobile number'); return false; }
    if (!isValidPhone(phone)) { setErrorMsg('Enter a valid 10-digit Indian phone number (starts with 6-9)'); return false; }
    if (!selectedStoreTypeObj) { setErrorMsg('Please select your shop type'); return false; }
    const pwdCheck = validatePassword(password);
    if (!pwdCheck.isValid) {
      setErrorMsg(pwdCheck.message || 'Password must be 8+ chars with uppercase, lowercase, number, and symbol');
      return false;
    }
    return true;
  };

  const handleRegister = async () => {
    if (loading) return;
    setErrorMsg('');
    if (!validate()) return;

    const trimmedFull = fullName.trim();
    const parts = trimmedFull.split(/\s+/);
    const cleanFirst = parts[0] || trimmedFull;
    const cleanSurname = parts.slice(1).join(' ') || '';
    const cleanPhone = normalizeIndianPhone(phone.trim());
    const cleanEmail = email.trim().toLowerCase();

    setLoading(true);
    try {
      await register({
        firstName: cleanFirst,
        surname: cleanSurname,
        name: trimmedFull,
        email: cleanEmail,
        phone: cleanPhone,
        storeType: selectedStoreTypeObj!.name,
        store_type_id: selectedStoreTypeObj!.id,
        store_type_code: selectedStoreTypeObj!.code,
        password,
      });
    } catch (err: any) {
      const status = err?.status || err?.statusCode;
      const msg: string = err?.message || err?.data?.detail || 'Registration failed. Please try again.';
      setErrorMsg(msg);
      if (status === 409 || msg.toLowerCase().includes('already exists')) {
        Alert.alert('Email Already Registered', msg, [
          { text: 'Go to Login', onPress: () => navigation.navigate('Login') },
          { text: 'Cancel', style: 'cancel' },
        ]);
      } else {
        Alert.alert('Registration Failed', msg);
      }
    } finally {
      setLoading(false);
    }
  };

  const isCompact = height < 700;
  const headerHeight = isCompact ? height * 0.22 : height * 0.26;
  const inputH = isCompact ? 44 : 48;
  const fieldGap = isCompact ? 8 : 10;

  return (
    <KeyboardAvoidingView
      style={styles.root}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <StatusBar backgroundColor="#FF6D00" barStyle="light-content" translucent={false} />

      {/* Wave Header */}
      <WaveHeader width={width} height={headerHeight} />

      {/* Header Content */}
      <View
        style={[
          styles.headerContent,
          { height: headerHeight, paddingTop: insets.top + (isCompact ? 4 : 8) },
        ]}
      >
        <View style={styles.headerRow}>
          {/* Back Button */}
          <TouchableOpacity
            style={styles.backBtn}
            onPress={() => navigation.goBack()}
            disabled={loading}
            activeOpacity={0.75}
          >
            <ArrowLeftIcon size={18} color="#FFFFFF" strokeWidth={2.4} />
          </TouchableOpacity>

          {/* TM Logo Badge & Brand Name */}
          <View style={styles.headerCenter}>
            <View style={styles.miniLogoBadge}>
              <Image
                source={require('../../assets/images/tm-logo.png')}
                style={styles.tmLogoImage}
                resizeMode="contain"
              />
            </View>
            <Text style={styles.brandTitle}>
              Tulsi <Text style={styles.brandHighlight}>Mart</Text>
            </Text>
          </View>

          <View style={{ width: 36 }} />
        </View>

        <Text style={[styles.headerSubtitle, isCompact && { fontSize: 12 }]}>
          Create Store Account
        </Text>
      </View>

      {/* Form Fields Directly on Page (No Card Box) */}
      <View
        style={[
          styles.bodyContent,
          {
            paddingTop: isCompact ? 8 : 14,
            paddingBottom: (insets.bottom || 10) + 8,
          },
        ]}
      >
        {/* Screen Title */}
        <View style={styles.titleRow}>
          <Text style={[styles.screenTitle, isCompact && { fontSize: 20 }]}>Sign Up</Text>
          <Text style={styles.screenSub}>Set up your store in minutes</Text>
        </View>

        {/* Error Notice */}
        {errorMsg ? (
          <View style={styles.errorBox}>
            <AlertTriangleIcon size={14} color="#DC2626" style={{ marginTop: 1 }} />
            <Text style={styles.errorText}>{errorMsg}</Text>
          </View>
        ) : null}

        {/* Form Container directly on page */}
        <View style={styles.fieldsContainer}>
          {/* Full Name */}
          <View style={[styles.fieldGroup, { marginBottom: fieldGap }]}>
            <Text style={styles.label}>Full Name *</Text>
            <View style={[styles.inputBox, { height: inputH }, focusedField === 'fullName' && styles.inputBoxFocused]}>
              <UserIcon size={17} color={focusedField === 'fullName' ? '#FF6D00' : '#888888'} />
              <TextInput
                style={styles.input}
                placeholder="Enter your full name"
                placeholderTextColor="#A0A0A0"
                value={fullName}
                onChangeText={(t) => { setFullName(t); if (errorMsg) setErrorMsg(''); }}
                editable={!loading}
                onFocus={() => setFocusedField('fullName')}
                onBlur={() => setFocusedField(null)}
              />
            </View>
          </View>

          {/* Email Address */}
          <View style={[styles.fieldGroup, { marginBottom: fieldGap }]}>
            <Text style={styles.label}>Email Address *</Text>
            <View style={[styles.inputBox, { height: inputH }, focusedField === 'email' && styles.inputBoxFocused]}>
              <MailIcon size={17} color={focusedField === 'email' ? '#FF6D00' : '#888888'} />
              <TextInput
                style={styles.input}
                placeholder="you@example.com"
                placeholderTextColor="#A0A0A0"
                value={email}
                onChangeText={(t) => { setEmail(t); if (errorMsg) setErrorMsg(''); }}
                keyboardType="email-address"
                autoCapitalize="none"
                autoCorrect={false}
                editable={!loading}
                onFocus={() => setFocusedField('email')}
                onBlur={() => setFocusedField(null)}
              />
            </View>
          </View>

          {/* Mobile & Shop Type Row */}
          <View style={[styles.nameRow, { marginBottom: fieldGap }]}>
            {/* Mobile Number */}
            <View style={{ flex: 1.15 }}>
              <Text style={styles.label}>Mobile *</Text>
              <View style={[styles.inputBox, { height: inputH }, focusedField === 'phone' && styles.inputBoxFocused]}>
                <PhoneIcon size={16} color={focusedField === 'phone' ? '#FF6D00' : '#888888'} />
                <Text style={styles.countryCode}>+91</Text>
                <TextInput
                  style={styles.input}
                  placeholder="9876543210"
                  placeholderTextColor="#A0A0A0"
                  value={phone}
                  onChangeText={(t) => { setPhone(t.replace(/\D/g, '').slice(0, 10)); if (errorMsg) setErrorMsg(''); }}
                  keyboardType="number-pad"
                  maxLength={10}
                  editable={!loading}
                  onFocus={() => setFocusedField('phone')}
                  onBlur={() => setFocusedField(null)}
                />
              </View>
            </View>

            {/* Shop Type */}
            <View style={{ flex: 1 }}>
              <Text style={styles.label}>Shop Type *</Text>
              <TouchableOpacity
                style={[styles.inputBox, { height: inputH, justifyContent: 'space-between' }]}
                onPress={() => setShowStoreTypeModal(true)}
                disabled={loading}
                activeOpacity={0.75}
              >
                <View style={styles.pickerLeft}>
                  <StoreIcon size={16} color={selectedStoreTypeObj ? '#FF6D00' : '#888888'} />
                  <Text
                    style={[styles.pickerText, !selectedStoreTypeObj && { color: '#A0A0A0' }]}
                    numberOfLines={1}
                  >
                    {selectedStoreTypeObj ? selectedStoreTypeObj.name.split(' ')[0] : 'Select'}
                  </Text>
                </View>
                <ChevronDownIcon size={15} color="#888888" />
              </TouchableOpacity>
            </View>
          </View>

          {/* Password (with toggle) */}
          <View style={[styles.fieldGroup, { marginBottom: fieldGap + 4 }]}>
            <Text style={styles.label}>Password *</Text>
            <View style={[styles.inputBox, { height: inputH }, focusedField === 'password' && styles.inputBoxFocused]}>
              <LockIcon size={17} color={focusedField === 'password' ? '#FF6D00' : '#888888'} />
              <TextInput
                style={styles.input}
                placeholder="Min 8 chars (Aa1@)"
                placeholderTextColor="#A0A0A0"
                value={password}
                onChangeText={(t) => { setPassword(t); if (errorMsg) setErrorMsg(''); }}
                secureTextEntry={!showPassword}
                editable={!loading}
                onFocus={() => setFocusedField('password')}
                onBlur={() => setFocusedField(null)}
                onSubmitEditing={handleRegister}
              />
              <TouchableOpacity
                onPress={() => setShowPassword((p) => !p)}
                hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
              >
                {showPassword
                  ? <EyeOffIcon size={17} color="#888888" />
                  : <EyeIcon size={17} color="#888888" />
                }
              </TouchableOpacity>
            </View>
          </View>

          {/* Create Account Button */}
          <TouchableOpacity
            style={[styles.primaryBtn, loading && styles.primaryBtnDisabled]}
            onPress={handleRegister}
            disabled={loading}
            activeOpacity={0.85}
          >
            {loading ? (
              <View style={styles.btnInner}>
                <ActivityIndicator color="#FFFFFF" size="small" />
                <Text style={styles.primaryBtnText}>Creating Account...</Text>
              </View>
            ) : (
              <View style={styles.btnInner}>
                <Text style={styles.primaryBtnText}>Create Account</Text>
                <ArrowRightIcon size={18} color="#FFFFFF" strokeWidth={2.4} />
              </View>
            )}
          </TouchableOpacity>
        </View>

        {/* Footer */}
        <View style={styles.footer}>
          <Text style={styles.footerMuted}>Already have an account? </Text>
          <TouchableOpacity onPress={() => navigation.navigate('Login')} disabled={loading} activeOpacity={0.7}>
            <Text style={styles.footerLink}>Sign In</Text>
          </TouchableOpacity>
        </View>
      </View>

      {/* Store Type Modal */}
      <Modal
        visible={showStoreTypeModal}
        transparent
        animationType="slide"
        onRequestClose={() => setShowStoreTypeModal(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={[styles.modalSheet, { paddingBottom: (insets.bottom || 16) + 10 }]}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Select Shop Type</Text>
              <TouchableOpacity onPress={() => setShowStoreTypeModal(false)} hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}>
                <CloseIcon size={22} color="#374151" />
              </TouchableOpacity>
            </View>
            {loadingTypes ? (
              <ActivityIndicator color="#FF6D00" style={{ marginVertical: 20 }} />
            ) : (
              <FlatList
                data={storeTypesList}
                keyExtractor={(item) => String(item.id)}
                showsVerticalScrollIndicator={false}
                renderItem={({ item }) => {
                  const selected = selectedStoreTypeObj?.id === item.id;
                  return (
                    <TouchableOpacity
                      style={[styles.typeRow, selected && styles.typeRowSelected]}
                      onPress={() => {
                        setSelectedStoreTypeObj(item);
                        setShowStoreTypeModal(false);
                        if (errorMsg) setErrorMsg('');
                      }}
                      activeOpacity={0.75}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={[styles.typeName, selected && { color: '#FF6D00' }]}>{item.name}</Text>
                        {item.description ? (
                          <Text style={styles.typeDesc} numberOfLines={1}>{item.description}</Text>
                        ) : null}
                      </View>
                      {selected ? <CheckIcon size={18} color="#FF6D00" strokeWidth={2.5} /> : null}
                    </TouchableOpacity>
                  );
                }}
              />
            )}
          </View>
        </View>
      </Modal>
    </KeyboardAvoidingView>
  );
};

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: '#FFFFFF',
  },
  headerContent: {
    justifyContent: 'center',
    paddingBottom: 10,
  },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
  },
  backBtn: {
    width: 36,
    height: 36,
    borderRadius: 12,
    backgroundColor: 'rgba(255,255,255,0.25)',
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.4)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerCenter: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 8,
  },
  miniLogoBadge: {
    width: 44,
    height: 44,
    borderRadius: 14,
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 4,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.16,
    shadowRadius: 6,
    elevation: 4,
  },
  tmLogoImage: {
    width: '100%',
    height: '100%',
  },
  brandTitle: {
    fontSize: 20,
    fontWeight: '900',
    color: '#FFFFFF',
    letterSpacing: 0.4,
  },
  brandHighlight: {
    color: '#FFE0B2',
  },
  headerSubtitle: {
    fontSize: 12.5,
    color: 'rgba(255,255,255,0.88)',
    fontWeight: '600',
    textAlign: 'center',
    marginTop: 4,
    letterSpacing: 0.2,
  },
  bodyContent: {
    flex: 1,
    paddingHorizontal: 20,
    justifyContent: 'space-between',
  },
  titleRow: {
    marginBottom: 4,
  },
  screenTitle: {
    fontSize: 22,
    fontWeight: '800',
    color: '#252525',
  },
  screenSub: {
    fontSize: 13,
    color: '#888888',
    fontWeight: '500',
    marginTop: 2,
  },
  fieldsContainer: {
    width: '100%',
  },
  errorBox: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 7,
    backgroundColor: '#FEF2F2',
    borderWidth: 1,
    borderColor: '#FECACA',
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 8,
    marginBottom: 6,
  },
  errorText: {
    flex: 1,
    fontSize: 12,
    fontWeight: '600',
    color: '#B91C1C',
    lineHeight: 16,
  },
  nameRow: {
    flexDirection: 'row',
    gap: 8,
  },
  fieldGroup: {},
  label: {
    fontSize: 12.5,
    fontWeight: '700',
    color: '#252525',
    marginBottom: 4,
  },
  inputBox: {
    flexDirection: 'row',
    alignItems: 'center',
    borderRadius: 13,
    borderWidth: 1.5,
    borderColor: '#E5E7EB',
    backgroundColor: '#F9FAFB',
    paddingHorizontal: 12,
    gap: 8,
  },
  inputBoxFocused: {
    borderColor: '#FF6D00',
    backgroundColor: '#FFFFFF',
    shadowColor: '#FF6D00',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 2,
  },
  input: {
    flex: 1,
    fontSize: 14,
    fontWeight: '500',
    color: '#252525',
    paddingVertical: 0,
  },
  countryCode: {
    fontSize: 13,
    fontWeight: '700',
    color: '#374151',
    paddingRight: 6,
    borderRightWidth: 1,
    borderRightColor: '#E5E7EB',
    marginRight: 2,
  },
  pickerLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    flex: 1,
  },
  pickerText: {
    fontSize: 13.5,
    fontWeight: '600',
    color: '#252525',
    flex: 1,
  },
  primaryBtn: {
    height: 50,
    borderRadius: 14,
    backgroundColor: '#FF6D00',
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: '#E65100',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.28,
    shadowRadius: 8,
    elevation: 5,
  },
  primaryBtnDisabled: {
    backgroundColor: '#FDBA74',
    shadowOpacity: 0,
    elevation: 0,
  },
  btnInner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  primaryBtnText: {
    fontSize: 15.5,
    fontWeight: '800',
    color: '#FFFFFF',
    letterSpacing: 0.2,
  },
  footer: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 4,
  },
  footerMuted: {
    fontSize: 13.5,
    color: '#888888',
    fontWeight: '500',
  },
  footerLink: {
    fontSize: 13.5,
    color: '#FF6D00',
    fontWeight: '800',
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(17, 24, 39, 0.5)',
    justifyContent: 'flex-end',
  },
  modalSheet: {
    backgroundColor: '#FFFFFF',
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    padding: 20,
    maxHeight: '72%',
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 14,
  },
  modalTitle: {
    fontSize: 17,
    fontWeight: '800',
    color: '#111827',
  },
  typeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 11,
    paddingHorizontal: 14,
    borderRadius: 11,
    borderWidth: 1,
    borderColor: '#F3F4F6',
    marginBottom: 7,
    gap: 10,
  },
  typeRowSelected: {
    backgroundColor: '#FFF7ED',
    borderColor: '#FF6D00',
  },
  typeName: {
    fontSize: 14.5,
    fontWeight: '700',
    color: '#111827',
  },
  typeDesc: {
    fontSize: 11.5,
    color: '#6B7280',
    marginTop: 2,
  },
});

export default RegisterScreen;
