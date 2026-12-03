import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
  useWindowDimensions,
  StatusBar,
  Image,
} from 'react-native';
import Svg, { Path, Circle, Defs, LinearGradient, Stop } from 'react-native-svg';
import { useNavigation } from '@react-navigation/native';
import { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { RootStackParamList } from '../../../navigation/types';
import { useAuth } from '../grocery_components/hooks/useAuth';
import { useScreenSystemBar, applySystemBarConfig } from '../grocery_components/utils/systemBar';
import { isValidEmail } from '../grocery_components/utils/validators';
import storage from '../../../api/storage';
import {
  MailIcon,
  LockIcon,
  EyeIcon,
  EyeOffIcon,
  AlertTriangleIcon,
  ArrowRightIcon,
} from '../grocery_components/components/branding/Icons';

type LoginNavProp = NativeStackNavigationProp<RootStackParamList, 'Login'>;

const LOCKOUT_DURATION_SECONDS = 600;

const formatTimer = (secs: number): string => {
  const m = Math.floor(secs / 60);
  const s = secs % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
};

// Orange gradient wave SVG header
const WaveHeader: React.FC<{ width: number; height: number }> = ({ width, height }) => (
  <Svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ position: 'absolute', top: 0, left: 0 }}>
    <Defs>
      <LinearGradient id="orangeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
        <Stop offset="0%" stopColor="#FF6D00" stopOpacity="1" />
        <Stop offset="100%" stopColor="#E65100" stopOpacity="1" />
      </LinearGradient>
    </Defs>
    <Path
      d={`M0 0 L${width} 0 L${width} ${height * 0.72} Q${width * 0.75} ${height * 0.95} ${width * 0.5} ${height * 0.82} Q${width * 0.25} ${height * 0.68} 0 ${height * 0.88} Z`}
      fill="url(#orangeGrad)"
    />
    {/* Decorative soft circles */}
    <Circle cx={width * 0.88} cy={height * 0.18} r={height * 0.14} fill="rgba(255,255,255,0.08)" />
    <Circle cx={width * 0.78} cy={height * 0.42} r={height * 0.09} fill="rgba(255,255,255,0.06)" />
    <Circle cx={width * 0.1} cy={height * 0.1} r={height * 0.1} fill="rgba(255,255,255,0.07)" />
  </Svg>
);

export const LoginScreen: React.FC = () => {
  const navigation = useNavigation<LoginNavProp>();
  const { login } = useAuth();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const isMountedRef = useRef(true);

  useScreenSystemBar({
    statusBg: '#FF6D00',
    statusLightIcons: true,
    navBg: '#FFFFFF',
    navLightIcons: false,
  });

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [retryCountdown, setRetryCountdown] = useState(0);
  const [focusedField, setFocusedField] = useState<'email' | 'password' | null>(null);

  useEffect(() => {
    isMountedRef.current = true;
    applySystemBarConfig({
      statusBg: '#FF6D00',
      statusLightIcons: true,
      navBg: '#FFFFFF',
      navLightIcons: false,
      translucent: false,
    });
    storage.getLoginLockout().then((lockData) => {
      if (!isMountedRef.current || !lockData) return;
      const remaining = Math.ceil((lockData.until - Date.now()) / 1000);
      if (remaining > 0) {
        if (lockData.email) setEmail(lockData.email);
        setRetryCountdown(remaining);
        setErrorMsg(`Too many failed attempts. Try again in ${formatTimer(remaining)}`);
      }
    });
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    if (retryCountdown <= 0) return;
    const timer = setInterval(() => {
      setRetryCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          storage.clearLoginLockout();
          setErrorMsg('');
          return 0;
        }
        const next = prev - 1;
        setErrorMsg(`Too many failed attempts. Try again in ${formatTimer(next)}`);
        return next;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [retryCountdown]);

  const handleLogin = async () => {
    if (loading || retryCountdown > 0) return;

    const trimmedEmail = email.trim().toLowerCase();
    if (!trimmedEmail) { setErrorMsg('Please enter your email address'); return; }
    if (!isValidEmail(trimmedEmail)) { setErrorMsg('Please enter a valid email address'); return; }
    if (!password) { setErrorMsg('Please enter your password'); return; }
    if (password.length < 6) { setErrorMsg('Password must be at least 6 characters'); return; }

    setErrorMsg('');
    setLoading(true);
    try {
      await login({ email: trimmedEmail, password }, { postAuthDelayMs: 3000 });
    } catch (err: any) {
      if (!isMountedRef.current) return;
      const status = err?.status || err?.statusCode;
      const msg: string = err?.message || err?.data?.detail || 'Incorrect email or password.';
      if (status === 429 || msg.toLowerCase().includes('too many')) {
        const waitSecs = Math.max(1, Number(err?.retryAfter || err?.data?.retryAfter || LOCKOUT_DURATION_SECONDS));
        const until = Date.now() + waitSecs * 1000;
        await storage.setLoginLockout(until, trimmedEmail, 3);
        setRetryCountdown(waitSecs);
        setErrorMsg(`Too many failed attempts. Try again in ${formatTimer(waitSecs)}`);
      } else {
        setErrorMsg(msg);
      }
    } finally {
      if (isMountedRef.current) setLoading(false);
    }
  };

  const isCompact = height < 700;
  const isLocked = retryCountdown > 0;
  const isDisabled = loading || isLocked;

  const headerHeight = isCompact ? height * 0.30 : height * 0.35;
  const statusBarHeight = insets.top;

  return (
    <KeyboardAvoidingView
      style={styles.root}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <StatusBar backgroundColor="#FF6D00" barStyle="light-content" translucent={false} />

      {/* Wave Header */}
      <WaveHeader width={width} height={headerHeight} />

      {/* Header Content with TM Logo */}
      <View
        style={[
          styles.headerContent,
          {
            height: headerHeight,
            paddingTop: statusBarHeight + (isCompact ? 8 : 12),
          },
        ]}
      >
        {/* TM Logo Badge */}
        <View style={styles.logoBadge}>
          <Image
            source={require('../../../assets/images/tm-logo.png')}
            style={styles.tmLogoImage}
            resizeMode="contain"
          />
        </View>
        <Text style={styles.brandTitle}>
          Tulsi <Text style={styles.brandHighlight}>Mart</Text>
        </Text>
        <Text style={[styles.headerSubtitle, isCompact && { fontSize: 12 }]}>
          Business Management App
        </Text>
      </View>

      {/* Form Fields Direct on Page (No Card Box) */}
      <View
        style={[
          styles.bodyContent,
          {
            paddingTop: isCompact ? 10 : 16,
            paddingBottom: (insets.bottom || 12) + 8,
          },
        ]}
      >
        {/* Welcome Section */}
        <View style={styles.welcomeRow}>
          <Text style={[styles.welcomeTitle, isCompact && { fontSize: 21 }]}>
            Welcome Back!
          </Text>
          <Text style={styles.welcomeSub}>Sign in to continue to your store</Text>
        </View>

        {/* Error Alert */}
        {errorMsg ? (
          <View style={[styles.errorBox, isLocked && styles.lockoutBox]}>
            <AlertTriangleIcon size={16} color={isLocked ? '#C2410C' : '#DC2626'} style={{ marginTop: 1 }} />
            <Text style={[styles.errorText, isLocked && { color: '#9A3412' }]}>{errorMsg}</Text>
          </View>
        ) : null}

        {/* Form Inputs directly on screen */}
        <View style={styles.fieldsContainer}>
          {/* Email Field */}
          <View style={[styles.fieldGroup, isCompact && { marginBottom: 12 }]}>
            <Text style={styles.label}>Email Address</Text>
            <View style={[styles.inputBox, focusedField === 'email' && styles.inputBoxFocused, isLocked && styles.inputBoxDisabled]}>
              <MailIcon size={18} color={focusedField === 'email' ? '#FF6D00' : '#888888'} />
              <TextInput
                style={styles.input}
                placeholder="you@example.com"
                placeholderTextColor="#A0A0A0"
                value={email}
                onChangeText={(t) => { setEmail(t); if (errorMsg && !isLocked) setErrorMsg(''); }}
                keyboardType="email-address"
                autoCapitalize="none"
                autoCorrect={false}
                editable={!isDisabled}
                onFocus={() => setFocusedField('email')}
                onBlur={() => setFocusedField(null)}
                returnKeyType="next"
              />
            </View>
          </View>

          {/* Password Field */}
          <View style={[styles.fieldGroup, isCompact && { marginBottom: 8 }]}>
            <Text style={styles.label}>Password</Text>
            <View style={[styles.inputBox, focusedField === 'password' && styles.inputBoxFocused, isLocked && styles.inputBoxDisabled]}>
              <LockIcon size={18} color={focusedField === 'password' ? '#FF6D00' : '#888888'} />
              <TextInput
                style={styles.input}
                placeholder="Enter your password"
                placeholderTextColor="#A0A0A0"
                value={password}
                onChangeText={(t) => { setPassword(t); if (errorMsg && !isLocked) setErrorMsg(''); }}
                secureTextEntry={!showPassword}
                editable={!isDisabled}
                onFocus={() => setFocusedField('password')}
                onBlur={() => setFocusedField(null)}
                returnKeyType="done"
                onSubmitEditing={handleLogin}
              />
              <TouchableOpacity
                onPress={() => setShowPassword((prev) => !prev)}
                hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
                disabled={isDisabled}
              >
                {showPassword
                  ? <EyeOffIcon size={18} color="#888888" />
                  : <EyeIcon size={18} color="#888888" />
                }
              </TouchableOpacity>
            </View>
          </View>

          {/* Forgot Password */}
          <View style={styles.forgotRow}>
            <TouchableOpacity
              onPress={() => navigation.navigate('ForgotPassword')}
              disabled={loading}
              activeOpacity={0.7}
            >
              <Text style={styles.forgotText}>Forgot Password?</Text>
            </TouchableOpacity>
          </View>

          {/* Login Button */}
          <TouchableOpacity
            style={[styles.primaryBtn, isDisabled && styles.primaryBtnDisabled]}
            onPress={handleLogin}
            disabled={isDisabled}
            activeOpacity={0.85}
          >
            {loading ? (
              <View style={styles.btnInner}>
                <ActivityIndicator color="#FFFFFF" size="small" />
                <Text style={styles.primaryBtnText}>Signing In...</Text>
              </View>
            ) : isLocked ? (
              <Text style={styles.primaryBtnText}>Locked ({formatTimer(retryCountdown)})</Text>
            ) : (
              <View style={styles.btnInner}>
                <Text style={styles.primaryBtnText}>Sign In</Text>
                <ArrowRightIcon size={18} color="#FFFFFF" strokeWidth={2.4} />
              </View>
            )}
          </TouchableOpacity>
        </View>

        {/* Footer Link */}
        <View style={styles.footer}>
          <Text style={styles.footerMuted}>Don't have a store account? </Text>
          <TouchableOpacity
            onPress={() => navigation.navigate('Register')}
            disabled={loading}
            activeOpacity={0.7}
          >
            <Text style={styles.footerLink}>Sign Up</Text>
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
    alignItems: 'center',
    justifyContent: 'center',
    paddingBottom: 22,
  },
  logoBadge: {
    width: 68,
    height: 68,
    borderRadius: 22,
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 8,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.16,
    shadowRadius: 8,
    elevation: 6,
    padding: 6,
  },
  tmLogoImage: {
    width: '100%',
    height: '100%',
  },
  brandTitle: {
    fontSize: 24,
    fontWeight: '900',
    color: '#FFFFFF',
    letterSpacing: 0.5,
  },
  brandHighlight: {
    color: '#FFE0B2',
  },
  headerSubtitle: {
    fontSize: 13,
    color: 'rgba(255,255,255,0.85)',
    fontWeight: '500',
    marginTop: 2,
    letterSpacing: 0.3,
  },
  bodyContent: {
    flex: 1,
    paddingHorizontal: 22,
    justifyContent: 'space-between',
  },
  welcomeRow: {
    marginBottom: 4,
  },
  welcomeTitle: {
    fontSize: 23,
    fontWeight: '800',
    color: '#252525',
    letterSpacing: 0.2,
  },
  welcomeSub: {
    fontSize: 13.5,
    color: '#888888',
    fontWeight: '500',
    marginTop: 3,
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
    borderRadius: 12,
    paddingHorizontal: 12,
    paddingVertical: 10,
    marginBottom: 8,
  },
  lockoutBox: {
    backgroundColor: '#FFF7ED',
    borderColor: '#FED7AA',
  },
  errorText: {
    flex: 1,
    fontSize: 12.5,
    fontWeight: '600',
    color: '#B91C1C',
    lineHeight: 17,
  },
  fieldGroup: {
    marginBottom: 14,
  },
  label: {
    fontSize: 13,
    fontWeight: '700',
    color: '#252525',
    marginBottom: 6,
  },
  inputBox: {
    flexDirection: 'row',
    alignItems: 'center',
    height: 50,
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
    shadowOpacity: 0.12,
    shadowRadius: 6,
    elevation: 2,
  },
  inputBoxDisabled: {
    opacity: 0.65,
  },
  input: {
    flex: 1,
    fontSize: 14.5,
    fontWeight: '500',
    color: '#252525',
    paddingVertical: 0,
  },
  forgotRow: {
    alignItems: 'flex-end',
    marginBottom: 18,
    marginTop: 2,
  },
  forgotText: {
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
    fontSize: 16,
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

export default LoginScreen;
