import React, { useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  Animated,
  Easing,
  Image,
  ActivityIndicator,
  useWindowDimensions,
} from 'react-native';
import Svg, { Defs, LinearGradient, Stop, Rect, Path, Circle } from 'react-native-svg';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { applySystemBarConfig } from '../grocery_components/utils/systemBar';

const LOGO_ASSET = require('../../../assets/images/tm-logo.png');

export const SplashScreen: React.FC = () => {
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();

  const fadeAnim = useRef(new Animated.Value(0)).current;
  const scaleAnim = useRef(new Animated.Value(0.94)).current;

  useEffect(() => {
    applySystemBarConfig({
      statusBg: '#FF6D00',
      statusLightIcons: true,
      navBg: '#FFFFFF',
      navLightIcons: false,
      translucent: false,
    });

    Animated.parallel([
      Animated.timing(fadeAnim, {
        toValue: 1,
        duration: 320,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: true,
      }),
      Animated.spring(scaleAnim, {
        toValue: 1,
        friction: 8,
        tension: 70,
        useNativeDriver: true,
      }),
    ]).start();
  }, [fadeAnim, scaleAnim]);

  const isCompact = height < 700;
  const curveHeight = Math.max(92, Math.min(120, height * 0.13)) + insets.bottom;
  const badgeSize = isCompact ? 104 : 120;

  return (
    <View style={styles.root}>
      {/* Smooth Orange Theme Gradient */}
      <Svg width={width} height={height} style={StyleSheet.absoluteFill} pointerEvents="none">
        <Defs>
          <LinearGradient id="orangeGrad" x1="0%" y1="0%" x2="0%" y2="100%">
            <Stop offset="0%" stopColor="#FF7A14" />
            <Stop offset="100%" stopColor="#E65100" />
          </LinearGradient>
        </Defs>
        <Rect x="0" y="0" width={width} height={height} fill="url(#orangeGrad)" />
        <Circle cx={width * 0.88} cy={height * 0.12} r={width * 0.28} fill="#FFFFFF" fillOpacity="0.06" />
        <Circle cx={width * 0.12} cy={height * 0.38} r={width * 0.2} fill="#FFFFFF" fillOpacity="0.05" />
      </Svg>

      {/* Center Brand Showcase */}
      <Animated.View
        style={[
          styles.centerContent,
          {
            paddingTop: insets.top || 16,
            paddingBottom: curveHeight,
            opacity: fadeAnim,
            transform: [{ scale: scaleAnim }],
          },
        ]}
      >
        <View
          style={[
            styles.logoCard,
            {
              width: badgeSize,
              height: badgeSize,
              borderRadius: badgeSize * 0.28,
            },
          ]}
        >
          <Image
            source={LOGO_ASSET}
            style={{ width: badgeSize * 0.72, height: badgeSize * 0.72 }}
            resizeMode="contain"
          />
        </View>

        <Text style={[styles.brandName, isCompact && { fontSize: 30 }]}>Tulsi Mart</Text>
        <Text style={styles.tagline}>Smart Store • Fast Billing • Business Growth</Text>
      </Animated.View>

      {/* Clean Curved White Footer */}
      <View style={[styles.bottomCurveContainer, { height: curveHeight }]}>
        <Svg
          width={width}
          height={curveHeight}
          viewBox={`0 0 ${width} ${curveHeight}`}
          style={StyleSheet.absoluteFill}
        >
          <Path
            d={`M0,30 Q${width / 2},-18 ${width},30 L${width},${curveHeight} L0,${curveHeight} Z`}
            fill="#FFFFFF"
          />
        </Svg>

        <View style={[styles.footerInner, { paddingBottom: Math.max(12, insets.bottom + 6) }]}>
          <ActivityIndicator size="small" color="#FF6D00" />
          <Text style={styles.footerLabel}>Opening your store...</Text>
        </View>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: '#FF6D00',
  },
  centerContent: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 28,
  },
  logoCard: {
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 10 },
    shadowOpacity: 0.18,
    shadowRadius: 18,
    elevation: 10,
    marginBottom: 22,
  },
  brandName: {
    fontSize: 34,
    fontWeight: '900',
    color: '#FFFFFF',
    letterSpacing: 0.5,
  },
  tagline: {
    marginTop: 8,
    fontSize: 13.5,
    fontWeight: '600',
    color: 'rgba(255, 255, 255, 0.92)',
    textAlign: 'center',
    letterSpacing: 0.3,
  },
  bottomCurveContainer: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    justifyContent: 'flex-end',
    alignItems: 'center',
  },
  footerInner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  footerLabel: {
    fontSize: 13,
    fontWeight: '700',
    color: '#E65100',
    letterSpacing: 0.2,
  },
});

export default SplashScreen;
