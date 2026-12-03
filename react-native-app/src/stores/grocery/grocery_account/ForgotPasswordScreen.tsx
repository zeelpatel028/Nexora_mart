import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  Alert,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
  useWindowDimensions,
  StatusBar,
  Image,
} from 'react-native';
import Svg, { Path, Circle, Defs, LinearGradient, Stop } from 'react-native-svg';
import { useNavigation } from '@react-navigation/native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useScreenSystemBar, applySystemBarConfig } from '../grocery_components/utils/systemBar';
import { isValidEmail, validatePassword } from '../grocery_components/utils/validators';
import authService from '../grocery_components/services/authService';
import {
  MailIcon,
  LockIcon,
  EyeIcon,
  EyeOffIcon,
  ArrowLeftIcon,
  ArrowRightIcon,
  KeyIcon,
  CheckIcon,
  AlertTriangleIcon,
} from '../grocery_components/components/branding/Icons';

type Step = 'request' | 'verify' | 'new_password';

// Wave header for ForgotPassword
const WaveHeader: React.FC<{ width: number; height: number }> = ({ width, height }) => (
  <Svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ position: 'absolute', top: 0, left: 0 }}>
    <Defs>
      <LinearGradient id="orangeGradFP" x1="0%" y1="0%" x2="100%" y2="100%">
        <Stop offset="0%" stopColor="#FF6D00" stopOpacity="1" />
        <Stop offset="100%" stopColor="#E65100" stopOpacity="1" />
      </LinearGradient>
    </Defs>
    <Path
      d={`M0 0 L${width} 0 L${width} ${height * 0.70} Q${width * 0.75} ${height * 0.94} ${width * 0.5} ${height * 0.78} Q${width * 0.25} ${height * 0.62} 0 ${height * 0.86} Z`}
      fill="url(#orangeGradFP)"
    />
    <Circle cx={width * 0.88} cy={height * 0.22} r={height * 0.15} fill="rgba(255,255,255,0.08)" />
    <Circle cx={width * 0.1} cy={height * 0.12} r={height * 0.1} fill="rgba(255,255,255,0.07)" />
  </Svg>
);

export const ForgotPasswordScreen: React.FC = () => {
  const navigation = useNavigation<any>();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();

  useScreenSystemBar({
    statusBg: '#FF6D00',
    statusLightIcons: true,
    navBg: '#FFFFFF',
    navLightIcons: false,
  });

  const [step, setStep] = useState<Step>('request');
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [errorMsg, setErrorMsg] = useState('');
  const [infoMsg, setInfoMsg] = useState('');
  const [loading, setLoading] = useState(false);
  const [focusedField, setFocusedField] = useState<string | null>(null);

  useEffect(() => {
    applySystemBarConfig({
      statusBg: '#FF6D00',
      statusLightIcons: true,
      navBg: '#FFFFFF',
      navLightIcons: false,
      translucent: false,
    });
  }, []);

  const stepNum = step === 'request' ? 1 : step === 'verify' ? 2 : 3;

  const handleRequestOtp = async () => {
    if (loading) return;
    setErrorMsg('');
    setInfoMsg('');
    const trimmed = email.trim().toLowerCase();
    if (!trimmed) { setErrorMsg('Please enter your registered email address'); return; }
    if (!isValidEmail(trimmed)) { setErrorMsg('Please enter a valid email address'); return; }

    setLoading(true);
    try {
      const res = await authService.forgotPassword(trimmed);
      setStep('verify');
      setInfoMsg(
        res?.otp
          ? `OTP sent to ${trimmed} (Code: ${res.otp})`
          : `Verification code sent to ${trimmed}`
      );
    } catch (err: any) {
      setErrorMsg(err?.message || err?.data?.detail || 'Failed to send verification OTP.');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async () => {
    if (loading) return;
    setErrorMsg('');
    const code = otp.trim();
    if (!code || code.length < 4) { setErrorMsg('Please enter the 6-digit OTP code'); return; }

    setLoading(true);
    try {
      await authService.verifyOtp(email.trim().toLowerCase(), code);
      setInfoMsg('');
      setStep('new_password');
    } catch (err: any) {
      setErrorMsg(err?.message || err?.data?.detail || 'Invalid or expired OTP code.');
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async () => {
    if (loading) return;
    setErrorMsg('');
    const pwdCheck = validatePassword(newPassword);
    if (!pwdCheck.isValid) {
      setErrorMsg(pwdCheck.message || 'Password must be 8+ chars with uppercase, lowercase, number, and symbol');
      return;
    }
    if (newPassword !== confirmPassword) { setErrorMsg('Passwords do not match'); return; }

    setLoading(true);
    try {
      await authService.resetPassword(email.trim().toLowerCase(), otp.trim(), newPassword);
      Alert.alert(
        'Password Reset Successful',
        'Your password has been updated. Please sign in with your new password.',
        [{ text: 'Back to Login', onPress: () => navigation.navigate('Login') }]
      );
    } catch (err: any) {
      setErrorMsg(err?.message || err?.data?.detail || 'Failed to update password.');
    } finally {
      setLoading(false);
    }
  };

  const isCompact = height < 700;
  const headerHeight = isCompact ? height * 0.23 : height * 0.27;
  const inputH = isCompact ? 48 : 50;

  const STEPS = ['Email', 'Verify OTP', 'New Password'];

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
          { height: headerHeight, paddingTop: insets.top + (isCompact ? 6 : 10) },
        ]}
      >
        <View style={styles.headerRow}>
          {/* Back Button */}
          <TouchableOpacity
            style={styles.backBtn}
            onPress={() => {
              if (step === 'verify') { setStep('request'); setErrorMsg(''); setInfoMsg(''); }
              else if (step === 'new_password') { setStep('verify'); setErrorMsg(''); }
              else navigation.goBack();
            }}
            disabled={loading}
            activeOpacity={0.75}
          >
            <ArrowLeftIcon size={18} color="#FFFFFF" strokeWidth={2.4} />
          </TouchableOpacity>

          {/* TM Logo Badge & Brand Name */}
          <View style={styles.headerCenter}>
            <View style={styles.miniLogoBadge}>
              <Image
                source={require('../../../assets/images/tm-logo.png')}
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

        {/* Step Progress Indicators */}
        <View style={[styles.stepRow, { marginTop: isCompact ? 8 : 12 }]}>
          {STEPS.map((label, idx) => {
            const stepIndex = idx + 1;
            const isActive = stepNum >= stepIndex;
            const isCurrent = stepNum === stepIndex;
            return (
              <React.Fragment key={label}>
                <View style={styles.stepItem}>
                  <View style={[styles.stepDot, isActive && styles.stepDotActive, isCurrent && styles.stepDotCurrent]}>
                    {stepNum > stepIndex ? (
                      <CheckIcon size={12} color="#FF6D00" strokeWidth={3} />
                    ) : (
                      <Text style={[styles.stepNum, isActive && styles.stepNumActive]}>{stepIndex}</Text>
                    )}
                  </View>
                  <Text style={[styles.stepLabel, isActive && styles.stepLabelActive]}>{label}</Text>
                </View>
                {idx < STEPS.length - 1 && (
                  <View style={[styles.stepLine, stepNum > stepIndex && styles.stepLineActive]} />
                )}
              </React.Fragment>
            );
          })}
        </View>
      </View>

      {/* Form Fields Directly on Page (No Card Box) */}
      <View
        style={[
          styles.bodyContent,
          {
            paddingTop: isCompact ? 10 : 16,
            paddingBottom: (insets.bottom || 12) + 8,
          },
        ]}
      >
        {/* Title Area */}
        <View style={styles.titleRow}>
          <Text style={[styles.screenTitle, isCompact && { fontSize: 20 }]}>
            {step === 'request' ? 'Forgot Password?' : step === 'verify' ? 'Verify OTP' : 'Set New Password'}
          </Text>
          <Text style={styles.screenSub}>
            {step === 'request'
              ? 'Enter your registered email to receive an OTP'
              : step === 'verify'
              ? `Enter the 6-digit OTP code sent to ${email}`
              : 'Create a strong new password for your account'
            }
          </Text>
        </View>

        {/* Error Notice */}
        {errorMsg ? (
          <View style={styles.errorBox}>
            <AlertTriangleIcon size={15} color="#DC2626" style={{ marginTop: 1 }} />
            <Text style={styles.errorText}>{errorMsg}</Text>
          </View>
        ) : null}

        {/* Info Notice */}
        {infoMsg ? (
          <View style={styles.infoBox}>
            <Text style={styles.infoText}>{infoMsg}</Text>
          </View>
        ) : null}

        {/* Fields Container directly on page */}
        <View style={styles.fieldsContainer}>
          {/* Step 1: Request OTP */}
          {step === 'request' && (
            <>
              <View style={[styles.fieldGroup, { marginBottom: 20 }]}>
                <Text style={styles.label}>Registered Email Address</Text>
                <View style={[styles.inputBox, { height: inputH }, focusedField === 'email' && styles.inputBoxFocused]}>
                  <MailIcon size={18} color={focusedField === 'email' ? '#FF6D00' : '#888888'} />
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
                    returnKeyType="done"
                    onSubmitEditing={handleRequestOtp}
                  />
                </View>
              </View>

              <TouchableOpacity
                style={[styles.primaryBtn, loading && styles.primaryBtnDisabled]}
                onPress={handleRequestOtp}
                disabled={loading}
                activeOpacity={0.85}
              >
                {loading ? (
                  <View style={styles.btnInner}>
                    <ActivityIndicator color="#FFFFFF" size="small" />
                    <Text style={styles.primaryBtnText}>Sending OTP...</Text>
                  </View>
                ) : (
                  <View style={styles.btnInner}>
                    <Text style={styles.primaryBtnText}>Send OTP</Text>
                    <ArrowRightIcon size={18} color="#FFFFFF" strokeWidth={2.4} />
                  </View>
                )}
              </TouchableOpacity>
            </>
          )}

          {/* Step 2: Verify OTP */}
          {step === 'verify' && (
            <>
              <View style={[styles.fieldGroup, { marginBottom: 10 }]}>
                <Text style={styles.label}>Enter 6-Digit OTP</Text>
                <View style={[styles.inputBox, { height: inputH }, focusedField === 'otp' && styles.inputBoxFocused]}>
                  <KeyIcon size={18} color={focusedField === 'otp' ? '#FF6D00' : '#888888'} />
                  <TextInput
                    style={[styles.input, styles.otpInput]}
                    placeholder="• • • • • •"
                    placeholderTextColor="#A0A0A0"
                    value={otp}
                    onChangeText={(t) => { setOtp(t.replace(/\D/g, '').slice(0, 6)); if (errorMsg) setErrorMsg(''); }}
                    keyboardType="number-pad"
                    maxLength={6}
                    editable={!loading}
                    onFocus={() => setFocusedField('otp')}
                    onBlur={() => setFocusedField(null)}
                    returnKeyType="done"
                    onSubmitEditing={handleVerifyOtp}
                  />
                </View>
              </View>

              <View style={[styles.resendRow, { marginBottom: 20 }]}>
                <TouchableOpacity
                  onPress={handleRequestOtp}
                  disabled={loading}
                  activeOpacity={0.7}
                >
                  <Text style={styles.resendText}>Resend OTP</Text>
                </TouchableOpacity>
              </View>

              <TouchableOpacity
                style={[styles.primaryBtn, loading && styles.primaryBtnDisabled]}
                onPress={handleVerifyOtp}
                disabled={loading}
                activeOpacity={0.85}
              >
                {loading ? (
                  <View style={styles.btnInner}>
                    <ActivityIndicator color="#FFFFFF" size="small" />
                    <Text style={styles.primaryBtnText}>Verifying...</Text>
                  </View>
                ) : (
                  <View style={styles.btnInner}>
                    <Text style={styles.primaryBtnText}>Verify OTP</Text>
                    <ArrowRightIcon size={18} color="#FFFFFF" strokeWidth={2.4} />
                  </View>
                )}
              </TouchableOpacity>
            </>
          )}

          {/* Step 3: New Password */}
          {step === 'new_password' && (
            <>
              <View style={[styles.fieldGroup, { marginBottom: isCompact ? 10 : 14 }]}>
                <Text style={styles.label}>New Password</Text>
                <View style={[styles.inputBox, { height: inputH }, focusedField === 'newpwd' && styles.inputBoxFocused]}>
                  <LockIcon size={18} color={focusedField === 'newpwd' ? '#FF6D00' : '#888888'} />
                  <TextInput
                    style={styles.input}
                    placeholder="Min 8 chars (Aa1@)"
                    placeholderTextColor="#A0A0A0"
                    value={newPassword}
                    onChangeText={(t) => { setNewPassword(t); if (errorMsg) setErrorMsg(''); }}
                    secureTextEntry={!showPassword}
                    editable={!loading}
                    onFocus={() => setFocusedField('newpwd')}
                    onBlur={() => setFocusedField(null)}
                  />
                  <TouchableOpacity
                    onPress={() => setShowPassword((p) => !p)}
                    hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
                  >
                    {showPassword ? <EyeOffIcon size={18} color="#888888" /> : <EyeIcon size={18} color="#888888" />}
                  </TouchableOpacity>
                </View>
              </View>

              <View style={[styles.fieldGroup, { marginBottom: 20 }]}>
                <Text style={styles.label}>Confirm New Password</Text>
                <View style={[styles.inputBox, { height: inputH }, focusedField === 'confirmpwd' && styles.inputBoxFocused]}>
                  <LockIcon size={18} color={focusedField === 'confirmpwd' ? '#FF6D00' : '#888888'} />
                  <TextInput
                    style={styles.input}
                    placeholder="Re-enter new password"
                    placeholderTextColor="#A0A0A0"
                    value={confirmPassword}
                    onChangeText={(t) => { setConfirmPassword(t); if (errorMsg) setErrorMsg(''); }}
                    secureTextEntry={!showConfirmPassword}
                    editable={!loading}
                    onFocus={() => setFocusedField('confirmpwd')}
                    onBlur={() => setFocusedField(null)}
                    returnKeyType="done"
                    onSubmitEditing={handleResetPassword}
                  />
                  <TouchableOpacity
                    onPress={() => setShowConfirmPassword((p) => !p)}
                    hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
                  >
                    {showConfirmPassword ? <EyeOffIcon size={18} color="#888888" /> : <EyeIcon size={18} color="#888888" />}
                  </TouchableOpacity>
                </View>
              </View>

              <TouchableOpacity
                style={[styles.primaryBtn, loading && styles.primaryBtnDisabled]}
                onPress={handleResetPassword}
                disabled={loading}
                activeOpacity={0.85}
              >
                {loading ? (
                  <View style={styles.btnInner}>
                    <ActivityIndicator color="#FFFFFF" size="small" />
                    <Text style={styles.primaryBtnText}>Resetting...</Text>
                  </View>
                ) : (
                  <View style={styles.btnInner}>
                    <CheckIcon size={18} color="#FFFFFF" strokeWidth={2.5} />
                    <Text style={styles.primaryBtnText}>Reset Password</Text>
                  </View>
                )}
              </TouchableOpacity>
            </>
          )}
        </View>

        {/* Footer */}
        <View style={styles.footer}>
          <Text style={styles.footerMuted}>Remembered your password? </Text>
          <TouchableOpacity onPress={() => navigation.navigate('Login')} disabled={loading} activeOpacity={0.7}>
            <Text style={styles.footerLink}>Sign In</Text>
          </TouchableOpacity>
        </View>
      </View>
    </KeyboardAvoidingView>
  );
};

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: '#FFFFFF',
  },
  headerContent: {
    justifyContent: 'flex-start',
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
  stepRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 20,
  },
  stepItem: {
    alignItems: 'center',
    gap: 4,
  },
  stepDot: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: 'rgba(255,255,255,0.25)',
    borderWidth: 1.5,
    borderColor: 'rgba(255,255,255,0.4)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepDotActive: {
    backgroundColor: '#FFFFFF',
    borderColor: '#FFFFFF',
  },
  stepDotCurrent: {
    backgroundColor: '#FFFFFF',
    borderColor: '#FFFFFF',
  },
  stepNum: {
    fontSize: 11.5,
    fontWeight: '800',
    color: 'rgba(255,255,255,0.8)',
  },
  stepNumActive: {
    color: '#FF6D00',
  },
  stepLabel: {
    fontSize: 10,
    fontWeight: '600',
    color: 'rgba(255,255,255,0.7)',
  },
  stepLabelActive: {
    color: '#FFFFFF',
    fontWeight: '700',
  },
  stepLine: {
    flex: 1,
    height: 2,
    backgroundColor: 'rgba(255,255,255,0.3)',
    marginHorizontal: 6,
    marginBottom: 14,
  },
  stepLineActive: {
    backgroundColor: '#FFFFFF',
  },
  bodyContent: {
    flex: 1,
    paddingHorizontal: 22,
    justifyContent: 'space-between',
  },
  titleRow: {
    marginBottom: 6,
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
    marginTop: 3,
    lineHeight: 18,
  },
  fieldsContainer: {
    width: '100%',
  },
  errorBox: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
    backgroundColor: '#FEF2F2',
    borderWidth: 1,
    borderColor: '#FECACA',
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 9,
    marginBottom: 10,
  },
  errorText: {
    flex: 1,
    fontSize: 12.5,
    fontWeight: '600',
    color: '#B91C1C',
    lineHeight: 17,
  },
  infoBox: {
    backgroundColor: '#FFF7ED',
    borderWidth: 1,
    borderColor: '#FED7AA',
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 9,
    marginBottom: 10,
  },
  infoText: {
    fontSize: 12.5,
    fontWeight: '600',
    color: '#9A3412',
    lineHeight: 17,
  },
  fieldGroup: {},
  label: {
    fontSize: 12.5,
    fontWeight: '700',
    color: '#252525',
    marginBottom: 6,
  },
  inputBox: {
    flexDirection: 'row',
    alignItems: 'center',
    borderRadius: 14,
    borderWidth: 1.5,
    borderColor: '#E5E7EB',
    backgroundColor: '#F9FAFB',
    paddingHorizontal: 14,
    gap: 10,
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
    fontSize: 14.5,
    fontWeight: '500',
    color: '#252525',
    paddingVertical: 0,
  },
  otpInput: {
    letterSpacing: 8,
    fontWeight: '800',
    fontSize: 20,
    textAlign: 'center',
  },
  resendRow: {
    alignItems: 'flex-end',
  },
  resendText: {
    fontSize: 13.5,
    fontWeight: '700',
    color: '#FF6D00',
  },
  primaryBtn: {
    height: 52,
    borderRadius: 14,
    backgroundColor: '#FF6D00',
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: '#E65100',
    shadowOffset: { width: 0, height: 5 },
    shadowOpacity: 0.3,
    shadowRadius: 10,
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
    letterSpacing: 0.3,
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
});

export default ForgotPasswordScreen;
