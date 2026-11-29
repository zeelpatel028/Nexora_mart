import React, { useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  Animated,
  Easing,
  useWindowDimensions,
} from 'react-native';
import Svg, {
  Defs,
  LinearGradient,
  Stop,
  Rect,
  Path,
  Circle,
  G,
} from 'react-native-svg';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { applySystemBarConfig } from '../grocery_components/utils/systemBar';

export const SplashScreen: React.FC = () => {
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();

  const fadeAnim = useRef(new Animated.Value(0)).current;
  const slideAnim = useRef(new Animated.Value(18)).current;
  const scaleAnim = useRef(new Animated.Value(0.92)).current;
  const dotPulse = useRef(new Animated.Value(0)).current;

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
        duration: 650,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: true,
      }),
      Animated.timing(slideAnim, {
        toValue: 0,
        duration: 650,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: true,
      }),
      Animated.spring(scaleAnim, {
        toValue: 1,
        friction: 7,
        tension: 60,
        useNativeDriver: true,
      }),
    ]).start();

    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(dotPulse, {
          toValue: 1,
          duration: 900,
          easing: Easing.inOut(Easing.ease),
          useNativeDriver: true,
        }),
        Animated.timing(dotPulse, {
          toValue: 0,
          duration: 900,
          easing: Easing.inOut(Easing.ease),
          useNativeDriver: true,
        }),
      ])
    );
    loop.start();
    return () => loop.stop();
  }, [fadeAnim, slideAnim, scaleAnim, dotPulse]);

  const isCompact = height < 700;
  const curveHeight = Math.max(96, Math.min(130, height * 0.14)) + insets.bottom;
  const illSize = Math.min(width * 0.68, isCompact ? 195 : 240);
  const logoSize = isCompact ? 68 : 78;

  return (
    <View style={styles.root}>
      {/* Full-screen Orange Gradient Background (#FF6D00 -> #E65100) */}
      <Svg
        width={width}
        height={height}
        style={StyleSheet.absoluteFill}
        pointerEvents="none"
      >
        <Defs>
          <LinearGradient id="orangeGrad" x1="0%" y1="0%" x2="0%" y2="100%">
            <Stop offset="0%" stopColor="#FF6D00" />
            <Stop offset="100%" stopColor="#E65100" />
          </LinearGradient>
        </Defs>
        <Rect x="0" y="0" width={width} height={height} fill="url(#orangeGrad)" />
        {/* Soft decorative highlights */}
        <Circle cx={width * 0.88} cy={height * 0.1} r={width * 0.28} fill="#FFFFFF" fillOpacity="0.06" />
        <Circle cx={width * 0.1} cy={height * 0.36} r={width * 0.22} fill="#FFFFFF" fillOpacity="0.05" />
      </Svg>

      {/* Main Content */}
      <View
        style={[
          styles.contentWrap,
          {
            paddingTop: (insets.top || 16) + (isCompact ? 18 : 30),
            paddingBottom: curveHeight + 8,
          },
        ]}
      >
        {/* Top Brand Block: White Cart + Leaf Logo, Large White Branding, Tagline */}
        <Animated.View
          style={[
            styles.brandBlock,
            {
              opacity: fadeAnim,
              transform: [{ translateY: slideAnim }, { scale: scaleAnim }],
            },
          ]}
        >
          <View
            style={[
              styles.logoBadge,
              {
                width: logoSize,
                height: logoSize,
                borderRadius: logoSize * 0.28,
              },
            ]}
          >
            <Svg width={logoSize * 0.62} height={logoSize * 0.62} viewBox="0 0 64 64" fill="none">
              {/* Leaf accent above cart */}
              <Path
                d="M36 9C43 9 49 13 50 20C43 21 37 17 36 9Z"
                fill="#FFFFFF"
                fillOpacity={0.95}
              />
              <Path
                d="M36 9C39 14 42 17 47 19"
                stroke="#FF6D00"
                strokeWidth={2}
                strokeLinecap="round"
              />
              {/* White shopping cart */}
              <Path
                d="M10 16H17L22.5 41H47.5L53 23H20"
                stroke="#FFFFFF"
                strokeWidth={4.2}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <Circle cx="25" cy="50" r="4.2" fill="#FFFFFF" />
              <Circle cx="45" cy="50" r="4.2" fill="#FFFFFF" />
            </Svg>
          </View>

          <Text style={[styles.brandName, isCompact && { fontSize: 32 }]}>
            Tulsi Mart
          </Text>
          <Text style={styles.tagline}>Smart Store • Better Business</Text>
        </Animated.View>

        {/* Center Heading + POS & Shopping Bag Illustration */}
        <Animated.View
          style={[
            styles.centerSection,
            {
              opacity: fadeAnim,
              transform: [{ translateY: slideAnim }],
            },
          ]}
        >
          <Text style={[styles.heading, isCompact && { fontSize: 20, lineHeight: 27 }]}>
            Grow Your Business{'\n'}with Tulsi Mart
          </Text>

          <View style={styles.illustrationWrap}>
            <Svg width={illSize} height={illSize * 0.78} viewBox="0 0 260 200" fill="none">
              {/* Soft ground shadow */}
              <Rect x="28" y="168" width="204" height="14" rx="7" fill="#000000" fillOpacity="0.14" />

              {/* POS Billing Machine (Left-Center) */}
              <G>
                {/* Base stand */}
                <Path d="M46 156L56 122H144L154 156H46Z" fill="#FFF3E0" />
                <Rect x="42" y="152" width="116" height="16" rx="5" fill="#FFFFFF" />
                {/* Screen frame */}
                <Rect x="54" y="40" width="92" height="84" rx="10" fill="#FFFFFF" />
                <Rect x="62" y="48" width="76" height="54" rx="6" fill="#FFF8F2" />
                {/* Screen receipt lines & chart bars */}
                <Rect x="68" y="55" width="38" height="6" rx="3" fill="#FF6D00" />
                <Rect x="68" y="66" width="58" height="4" rx="2" fill="#FFCC80" />
                <Rect x="68" y="75" width="48" height="4" rx="2" fill="#FFE0B2" />
                {/* Mini bar chart on POS screen */}
                <Rect x="70" y="88" width="8" height="10" rx="2" fill="#FFB74D" />
                <Rect x="82" y="83" width="8" height="15" rx="2" fill="#FF8A65" />
                <Rect x="94" y="79" width="8" height="19" rx="2" fill="#FF6D00" />
                {/* Keypad dots */}
                <Circle cx="74" cy="112" r="2.5" fill="#E65100" fillOpacity="0.45" />
                <Circle cx="86" cy="112" r="2.5" fill="#E65100" fillOpacity="0.45" />
                <Circle cx="98" cy="112" r="2.5" fill="#E65100" fillOpacity="0.45" />
                <Circle cx="110" cy="112" r="2.5" fill="#E65100" fillOpacity="0.45" />
                <Rect x="118" y="109" width="16" height="6" rx="3" fill="#FF6D00" />
                {/* Printed receipt strip coming out top */}
                <Path
                  d="M78 24H122V40H78V24Z"
                  fill="#FFFFFF"
                />
                <Rect x="85" y="29" width="24" height="3" rx="1.5" fill="#FF6D00" fillOpacity="0.7" />
                <Rect x="85" y="34" width="16" height="2.5" rx="1.25" fill="#FFAB91" />
              </G>

              {/* Card reader / scanner badge */}
              <Rect x="134" y="92" width="26" height="40" rx="6" fill="#FFE0B2" />
              <Rect x="139" y="98" width="16" height="10" rx="2" fill="#FF6D00" />
              <Circle cx="147" cy="120" r="4" fill="#FFFFFF" />

              {/* Orange Shopping Bag (Right Foreground) */}
              <G>
                {/* Bag handle */}
                <Path
                  d="M174 84V74C174 64.0589 182.059 56 192 56C201.941 56 210 64.0589 210 74V84"
                  stroke="#FFFFFF"
                  strokeWidth="5.5"
                  strokeLinecap="round"
                />
                {/* Bag body */}
                <Path
                  d="M156 84H228L235 164C235.4 168.4 231.9 172 227.5 172H156.5C152.1 172 148.6 168.4 149 164L156 84Z"
                  fill="#FF8F00"
                  stroke="#FFFFFF"
                  strokeWidth="3.5"
                />
                {/* Side fold */}
                <Path
                  d="M214 84L220 172H227.5C231.9 172 235.4 168.4 235 164L228 84H214Z"
                  fill="#E65100"
                  fillOpacity="0.45"
                />
                {/* Leaf + checkmark emblem on bag */}
                <Circle cx="190" cy="128" r="18" fill="#FFFFFF" />
                <Path
                  d="M182 128L188 134L199 122"
                  stroke="#FF6D00"
                  strokeWidth="3.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </G>
            </Svg>
          </View>
        </Animated.View>
      </View>

      {/* White Curved Bottom Section with Three Pagination Dots */}
      <View style={[styles.bottomCurveContainer, { height: curveHeight }]}>
        <Svg
          width={width}
          height={curveHeight}
          viewBox={`0 0 ${width} ${curveHeight}`}
          style={StyleSheet.absoluteFill}
        >
          <Path
            d={`M0,38 Q${width / 2},-18 ${width},38 L${width},${curveHeight} L0,${curveHeight} Z`}
            fill="#FFFFFF"
          />
        </Svg>

        <View style={[styles.dotsRow, { paddingBottom: Math.max(insets.bottom, 16) }]}>
          <Animated.View
            style={[
              styles.dotActive,
              {
                opacity: dotPulse.interpolate({
                  inputRange: [0, 1],
                  outputRange: [0.85, 1],
                }),
              },
            ]}
          />
          <View style={styles.dotInactive} />
          <View style={styles.dotInactive} />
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
  contentWrap: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 24,
  },
  brandBlock: {
    alignItems: 'center',
  },
  logoBadge: {
    backgroundColor: 'rgba(255, 255, 255, 0.2)',
    borderWidth: 1.5,
    borderColor: 'rgba(255, 255, 255, 0.4)',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 14,
  },
  brandName: {
    fontSize: 36,
    fontWeight: '900',
    color: '#FFFFFF',
    letterSpacing: 0.4,
  },
  tagline: {
    marginTop: 6,
    fontSize: 13.5,
    fontWeight: '600',
    color: 'rgba(255, 255, 255, 0.92)',
    letterSpacing: 0.6,
  },
  centerSection: {
    alignItems: 'center',
    width: '100%',
  },
  heading: {
    fontSize: 22,
    fontWeight: '800',
    color: '#FFFFFF',
    textAlign: 'center',
    lineHeight: 30,
    marginBottom: 14,
  },
  illustrationWrap: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  bottomCurveContainer: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    justifyContent: 'flex-end',
    alignItems: 'center',
  },
  dotsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    marginBottom: 16,
  },
  dotActive: {
    width: 26,
    height: 8,
    borderRadius: 4,
    backgroundColor: '#FF6D00',
  },
  dotInactive: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: '#FFD8B8',
  },
});

export default SplashScreen;
