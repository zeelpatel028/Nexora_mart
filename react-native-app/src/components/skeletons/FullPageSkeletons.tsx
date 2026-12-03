import React from 'react';
import { View, ScrollView, StyleSheet } from 'react-native';
import SkeletonLoader from '../../stores/grocery/grocery_components/components/common/SkeletonLoader';
import AppCard from '../../stores/grocery/grocery_components/components/common/AppCard';
import { useTheme } from '../../stores/grocery/grocery_components/hooks/useTheme';

/**
 * Shared full-page skeleton loaders styled like CustomerCardSkeleton.
 * Every screen renders a full-page layout matching its actual data structure.
 */

const SkelCard: React.FC<{ children: React.ReactNode; style?: any }> = ({ children, style }) => {
  const { colors } = useTheme();
  return (
    <AppCard
      style={[
        styles.card,
        { backgroundColor: colors.cardBg, borderColor: colors.cardBorder },
        style,
      ]}
    >
      {children}
    </AppCard>
  );
};

// 1. Customer / Khata List (KPI bar + search + 8 customer cards)
export const FullPageCustomerListSkeleton: React.FC<{ includeHeaderControls?: boolean }> = ({
  includeHeaderControls = true,
}) => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      {includeHeaderControls && (
        <>
          <SkelCard style={styles.kpiRowCard}>
            {[0, 1, 2].map((i) => (
              <View key={i} style={styles.kpiCol}>
                <SkeletonLoader width="70%" height={10} borderRadius={4} />
                <SkeletonLoader width="55%" height={18} borderRadius={5} style={{ marginTop: 6 }} />
                <SkeletonLoader width="50%" height={9} borderRadius={4} style={{ marginTop: 4 }} />
              </View>
            ))}
          </SkelCard>
          <SkeletonLoader width="100%" height={44} borderRadius={12} style={{ marginBottom: 12 }} />
        </>
      )}
      {Array.from({ length: 8 }).map((_, idx) => (
        <SkelCard key={idx}>
          <View style={styles.rowCenter}>
            <SkeletonLoader width={46} height={46} borderRadius={23} />
            <View style={styles.flexGap}>
              <SkeletonLoader width="62%" height={15} borderRadius={4} />
              <SkeletonLoader width="42%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <SkeletonLoader width={68} height={15} borderRadius={4} />
              <SkeletonLoader width={48} height={11} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
          </View>
          <View style={styles.cardFooterRow}>
            <SkeletonLoader width={72} height={12} borderRadius={4} />
            <SkeletonLoader width={84} height={12} borderRadius={4} />
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 2. Customer Ledger Detail (Profile header + 3 metrics + filter tabs + 7 bill rows)
export const FullPageCustomerDetailSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <SkelCard>
        <View style={styles.rowCenter}>
          <SkeletonLoader width={54} height={54} borderRadius={27} />
          <View style={styles.flexGap}>
            <SkeletonLoader width="60%" height={17} borderRadius={4} />
            <SkeletonLoader width="45%" height={12} borderRadius={4} style={{ marginTop: 6 }} />
            <SkeletonLoader width="55%" height={11} borderRadius={4} style={{ marginTop: 5 }} />
          </View>
        </View>
        <View style={[styles.rowBetween, { marginTop: 14 }]}>
          <SkeletonLoader width="48%" height={38} borderRadius={10} />
          <SkeletonLoader width="48%" height={38} borderRadius={10} />
        </View>
      </SkelCard>

      <View style={styles.threeColRow}>
        {[0, 1, 2].map((i) => (
          <SkelCard key={i} style={styles.threeColCard}>
            <SkeletonLoader width="75%" height={10} borderRadius={4} />
            <SkeletonLoader width="85%" height={16} borderRadius={5} style={{ marginTop: 6 }} />
          </SkelCard>
        ))}
      </View>

      <View style={styles.chipRow}>
        {[64, 68, 66, 56].map((w, i) => (
          <SkeletonLoader key={i} width={w} height={30} borderRadius={15} />
        ))}
      </View>

      {Array.from({ length: 7 }).map((_, idx) => (
        <SkelCard key={idx}>
          <View style={styles.rowBetween}>
            <View style={{ flex: 1 }}>
              <SkeletonLoader width="46%" height={14} borderRadius={4} />
              <SkeletonLoader width="32%" height={11} borderRadius={4} style={{ marginTop: 5 }} />
            </View>
            <SkeletonLoader width={58} height={22} borderRadius={11} />
          </View>
          <View style={styles.threeColRow}>
            <SkeletonLoader width="28%" height={13} borderRadius={4} />
            <SkeletonLoader width="28%" height={13} borderRadius={4} />
            <SkeletonLoader width="28%" height={13} borderRadius={4} />
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 3. Invoice Preview Screen (Shop header + customer + 6 item rows + GST summary + CTA buttons)
export const FullPageInvoiceSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <View style={[styles.page, { backgroundColor: colors.background }]}>
      <ScrollView contentContainerStyle={styles.scrollPad} showsVerticalScrollIndicator={false}>
        <SkelCard style={{ padding: 16 }}>
          <View style={styles.rowBetween}>
            <View style={{ flex: 1 }}>
              <SkeletonLoader width="58%" height={20} borderRadius={5} />
              <SkeletonLoader width="78%" height={12} borderRadius={4} style={{ marginTop: 8 }} />
              <SkeletonLoader width="52%" height={12} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
            <SkeletonLoader width={72} height={26} borderRadius={13} />
          </View>

          <View style={[styles.divider, { backgroundColor: colors.borderLight }]} />

          <View style={styles.rowBetween}>
            <View style={{ flex: 1 }}>
              <SkeletonLoader width="40%" height={11} borderRadius={4} />
              <SkeletonLoader width="65%" height={15} borderRadius={4} style={{ marginTop: 6 }} />
              <SkeletonLoader width="48%" height={12} borderRadius={4} style={{ marginTop: 5 }} />
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <SkeletonLoader width={85} height={13} borderRadius={4} />
              <SkeletonLoader width={72} height={11} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
          </View>

          <View style={[styles.divider, { backgroundColor: colors.borderLight }]} />

          {Array.from({ length: 6 }).map((_, idx) => (
            <View key={idx} style={[styles.rowBetween, { paddingVertical: 10 }]}>
              <View style={{ flex: 1 }}>
                <SkeletonLoader width="64%" height={14} borderRadius={4} />
                <SkeletonLoader width="38%" height={11} borderRadius={4} style={{ marginTop: 5 }} />
              </View>
              <SkeletonLoader width={66} height={15} borderRadius={4} />
            </View>
          ))}

          <View style={[styles.divider, { backgroundColor: colors.borderLight }]} />

          {[0, 1, 2].map((r) => (
            <View key={r} style={[styles.rowBetween, { marginTop: r === 0 ? 0 : 8 }]}>
              <SkeletonLoader width="36%" height={r === 2 ? 17 : 13} borderRadius={4} />
              <SkeletonLoader width="26%" height={r === 2 ? 17 : 13} borderRadius={4} />
            </View>
          ))}
        </SkelCard>
      </ScrollView>
      <View style={[styles.bottomBar, { backgroundColor: colors.surface, borderTopColor: colors.border }]}>
        <View style={styles.rowBetween}>
          <SkeletonLoader width="58%" height={44} borderRadius={10} />
          <SkeletonLoader width="38%" height={44} borderRadius={10} />
        </View>
        <SkeletonLoader width="100%" height={42} borderRadius={10} style={{ marginTop: 10 }} />
      </View>
    </View>
  );
};

// 4. Make Bill / POS Screen (Search + 2x3 product grid + Customer bar + Cart lines + Payment + Summary)
export const FullPagePosBillingSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <SkelCard>
        <View style={styles.rowBetween}>
          <SkeletonLoader width="48%" height={16} borderRadius={4} />
          <SkeletonLoader width={72} height={22} borderRadius={11} />
        </View>
        <SkeletonLoader width="100%" height={42} borderRadius={10} style={{ marginTop: 12 }} />
        <View style={styles.twoColGrid}>
          {Array.from({ length: 6 }).map((_, i) => (
            <View key={i} style={[styles.gridItem, { borderColor: colors.borderLight }]}>
              <SkeletonLoader width="80%" height={14} borderRadius={4} />
              <SkeletonLoader width="55%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
              <View style={[styles.rowBetween, { marginTop: 10 }]}>
                <SkeletonLoader width={50} height={15} borderRadius={4} />
                <SkeletonLoader width={48} height={26} borderRadius={8} />
              </View>
            </View>
          ))}
        </View>
      </SkelCard>

      <SkelCard>
        <SkeletonLoader width="44%" height={15} borderRadius={4} />
        <SkeletonLoader width="100%" height={48} borderRadius={10} style={{ marginTop: 10 }} />
      </SkelCard>

      <SkelCard>
        <SkeletonLoader width="38%" height={15} borderRadius={4} />
        {[0, 1, 2].map((i) => (
          <View key={i} style={[styles.rowBetween, { marginTop: 12 }]}>
            <SkeletonLoader width="52%" height={14} borderRadius={4} />
            <SkeletonLoader width={76} height={28} borderRadius={8} />
            <SkeletonLoader width={56} height={14} borderRadius={4} />
          </View>
        ))}
      </SkelCard>

      <SkelCard>
        <SkeletonLoader width="45%" height={15} borderRadius={4} />
        <View style={[styles.chipRow, { marginTop: 10 }]}>
          {[72, 64, 96, 86].map((w, i) => (
            <SkeletonLoader key={i} width={w} height={34} borderRadius={10} />
          ))}
        </View>
        <SkeletonLoader width="100%" height={48} borderRadius={12} style={{ marginTop: 14 }} />
      </SkelCard>
    </ScrollView>
  );
};

// 5. Home Dashboard (Greeting banner + 2x2 KPI cards + Quick Actions + Chart + Recent Invoices)
export const FullPageDashboardSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <SkeletonLoader width="100%" height={132} borderRadius={16} style={{ marginBottom: 14 }} />
      <View style={styles.twoColGrid}>
        {[0, 1, 2, 3].map((i) => (
          <SkelCard key={i} style={styles.kpiGridCard}>
            <View style={styles.rowBetween}>
              <SkeletonLoader width={36} height={36} borderRadius={10} />
              <SkeletonLoader width={42} height={12} borderRadius={4} />
            </View>
            <SkeletonLoader width="65%" height={18} borderRadius={5} style={{ marginTop: 12 }} />
            <SkeletonLoader width="50%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
          </SkelCard>
        ))}
      </View>

      <SkeletonLoader width="36%" height={15} borderRadius={4} style={{ marginTop: 8, marginBottom: 10 }} />
      <View style={[styles.rowBetween, { marginBottom: 14 }]}>
        {[0, 1, 2, 3].map((i) => (
          <SkeletonLoader key={i} width="23%" height={74} borderRadius={12} />
        ))}
      </View>

      <SkelCard>
        <SkeletonLoader width="45%" height={15} borderRadius={4} />
        <SkeletonLoader width="100%" height={130} borderRadius={10} style={{ marginTop: 12 }} />
      </SkelCard>

      {Array.from({ length: 4 }).map((_, i) => (
        <SkelCard key={i}>
          <View style={styles.rowBetween}>
            <View style={{ flex: 1 }}>
              <SkeletonLoader width="52%" height={14} borderRadius={4} />
              <SkeletonLoader width="36%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
            <SkeletonLoader width={68} height={15} borderRadius={4} />
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 6. Product & Inventory List (Search + Category chips + 8 Product Cards)
export const FullPageProductListSkeleton: React.FC<{ includeControls?: boolean }> = ({
  includeControls = false,
}) => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      {includeControls && (
        <>
          <SkeletonLoader width="100%" height={44} borderRadius={12} style={{ marginBottom: 10 }} />
          <View style={styles.chipRow}>
            {[96, 86, 78, 84].map((w, i) => (
              <SkeletonLoader key={i} width={w} height={32} borderRadius={16} />
            ))}
          </View>
        </>
      )}
      {Array.from({ length: 8 }).map((_, idx) => (
        <SkelCard key={idx}>
          <View style={styles.rowCenter}>
            <SkeletonLoader width={54} height={54} borderRadius={12} />
            <View style={styles.flexGap}>
              <SkeletonLoader width="68%" height={15} borderRadius={4} />
              <SkeletonLoader width="48%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
              <View style={[styles.rowBetween, { marginTop: 8 }]}>
                <SkeletonLoader width={66} height={14} borderRadius={4} />
                <SkeletonLoader width={64} height={18} borderRadius={9} />
              </View>
            </View>
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 7. Product Detail & Edit Product (Hero + 3 Price/Stock cards + 7 Spec rows + Batch card)
export const FullPageProductDetailSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <SkelCard>
        <View style={styles.rowCenter}>
          <SkeletonLoader width={68} height={68} borderRadius={14} />
          <View style={styles.flexGap}>
            <SkeletonLoader width="72%" height={18} borderRadius={5} />
            <SkeletonLoader width="46%" height={12} borderRadius={4} style={{ marginTop: 6 }} />
            <SkeletonLoader width="38%" height={20} borderRadius={10} style={{ marginTop: 8 }} />
          </View>
        </View>
      </SkelCard>
      <View style={styles.threeColRow}>
        {[0, 1, 2].map((i) => (
          <SkelCard key={i} style={styles.threeColCard}>
            <SkeletonLoader width="70%" height={10} borderRadius={4} />
            <SkeletonLoader width="80%" height={16} borderRadius={5} style={{ marginTop: 6 }} />
          </SkelCard>
        ))}
      </View>
      <SkelCard>
        <SkeletonLoader width="48%" height={15} borderRadius={4} style={{ marginBottom: 10 }} />
        {Array.from({ length: 7 }).map((_, i) => (
          <View key={i} style={[styles.rowBetween, { paddingVertical: 8 }]}>
            <SkeletonLoader width="38%" height={13} borderRadius={4} />
            <SkeletonLoader width="42%" height={13} borderRadius={4} />
          </View>
        ))}
      </SkelCard>
      <SkelCard>
        <SkeletonLoader width="44%" height={15} borderRadius={4} />
        <SkeletonLoader width="100%" height={56} borderRadius={10} style={{ marginTop: 10 }} />
      </SkelCard>
    </ScrollView>
  );
};

// 8. Supplier List (KPI summary + search + 8 Supplier cards)
export const FullPageSupplierListSkeleton: React.FC<{ includeControls?: boolean }> = ({
  includeControls = false,
}) => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      {includeControls && (
        <>
          <SkelCard style={styles.kpiRowCard}>
            {[0, 1, 2].map((i) => (
              <View key={i} style={styles.kpiCol}>
                <SkeletonLoader width="70%" height={10} borderRadius={4} />
                <SkeletonLoader width="58%" height={17} borderRadius={5} style={{ marginTop: 6 }} />
              </View>
            ))}
          </SkelCard>
          <SkeletonLoader width="100%" height={44} borderRadius={12} style={{ marginBottom: 12 }} />
        </>
      )}
      {Array.from({ length: 8 }).map((_, idx) => (
        <SkelCard key={idx}>
          <View style={styles.rowCenter}>
            <SkeletonLoader width={46} height={46} borderRadius={12} />
            <View style={styles.flexGap}>
              <SkeletonLoader width="64%" height={15} borderRadius={4} />
              <SkeletonLoader width="46%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <SkeletonLoader width={66} height={15} borderRadius={4} />
              <SkeletonLoader width={48} height={11} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
          </View>
          <View style={styles.cardFooterRow}>
            <SkeletonLoader width={88} height={12} borderRadius={4} />
            <SkeletonLoader width={72} height={12} borderRadius={4} />
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 9. Supplier Detail (Profile + Bank/GST + 7 Order cards)
export const FullPageSupplierDetailSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <SkelCard>
        <View style={styles.rowCenter}>
          <SkeletonLoader width={54} height={54} borderRadius={14} />
          <View style={styles.flexGap}>
            <SkeletonLoader width="66%" height={17} borderRadius={4} />
            <SkeletonLoader width="44%" height={12} borderRadius={4} style={{ marginTop: 6 }} />
            <SkeletonLoader width="52%" height={11} borderRadius={4} style={{ marginTop: 5 }} />
          </View>
        </View>
      </SkelCard>
      <View style={styles.threeColRow}>
        {[0, 1, 2].map((i) => (
          <SkelCard key={i} style={styles.threeColCard}>
            <SkeletonLoader width="72%" height={10} borderRadius={4} />
            <SkeletonLoader width="80%" height={16} borderRadius={5} style={{ marginTop: 6 }} />
          </SkelCard>
        ))}
      </View>
      {Array.from({ length: 7 }).map((_, idx) => (
        <SkelCard key={idx}>
          <View style={styles.rowBetween}>
            <SkeletonLoader width="44%" height={14} borderRadius={4} />
            <SkeletonLoader width={66} height={22} borderRadius={11} />
          </View>
          <SkeletonLoader width="72%" height={12} borderRadius={4} style={{ marginTop: 8 }} />
          <View style={[styles.rowBetween, { marginTop: 8 }]}>
            <SkeletonLoader width="30%" height={13} borderRadius={4} />
            <SkeletonLoader width="32%" height={13} borderRadius={4} />
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 10. Purchase Orders / Purchase List (Filter pills + 8 Order cards)
export const FullPagePurchaseListSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <View style={styles.chipRow}>
        {[66, 76, 78, 72].map((w, i) => (
          <SkeletonLoader key={i} width={w} height={32} borderRadius={16} />
        ))}
      </View>
      {Array.from({ length: 8 }).map((_, idx) => (
        <SkelCard key={idx}>
          <View style={styles.rowBetween}>
            <SkeletonLoader width="48%" height={15} borderRadius={4} />
            <SkeletonLoader width={70} height={22} borderRadius={11} />
          </View>
          <SkeletonLoader width="64%" height={12} borderRadius={4} style={{ marginTop: 8 }} />
          <View style={[styles.rowBetween, { marginTop: 10 }]}>
            <SkeletonLoader width="34%" height={14} borderRadius={4} />
            <SkeletonLoader width={84} height={28} borderRadius={8} />
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 11. Reports & Inventory Valuation (Period tabs + 2x2 KPI + Chart + 6 breakdown rows)
export const FullPageReportsSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <View style={styles.chipRow}>
        {[68, 76, 82, 82].map((w, i) => (
          <SkeletonLoader key={i} width={w} height={32} borderRadius={16} />
        ))}
      </View>
      <View style={styles.twoColGrid}>
        {[0, 1, 2, 3].map((i) => (
          <SkelCard key={i} style={styles.kpiGridCard}>
            <SkeletonLoader width="58%" height={11} borderRadius={4} />
            <SkeletonLoader width="76%" height={20} borderRadius={5} style={{ marginTop: 8 }} />
            <SkeletonLoader width="48%" height={10} borderRadius={4} style={{ marginTop: 6 }} />
          </SkelCard>
        ))}
      </View>
      <SkelCard>
        <SkeletonLoader width="44%" height={15} borderRadius={4} />
        <SkeletonLoader width="100%" height={170} borderRadius={12} style={{ marginTop: 12 }} />
      </SkelCard>
      {Array.from({ length: 6 }).map((_, i) => (
        <SkelCard key={i}>
          <View style={styles.rowBetween}>
            <SkeletonLoader width="52%" height={14} borderRadius={4} />
            <SkeletonLoader width="28%" height={14} borderRadius={4} />
          </View>
          <SkeletonLoader width="38%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 12. Expenses & Finance (Total Hero Card + Category Filter + 8 Expense rows)
export const FullPageFinanceSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <SkelCard>
        <SkeletonLoader width="45%" height={12} borderRadius={4} />
        <SkeletonLoader width="60%" height={24} borderRadius={6} style={{ marginTop: 8 }} />
        <SkeletonLoader width="52%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
      </SkelCard>
      <View style={styles.chipRow}>
        {[64, 82, 74, 78].map((w, i) => (
          <SkeletonLoader key={i} width={w} height={30} borderRadius={15} />
        ))}
      </View>
      {Array.from({ length: 8 }).map((_, i) => (
        <SkelCard key={i}>
          <View style={styles.rowCenter}>
            <SkeletonLoader width={42} height={42} borderRadius={12} />
            <View style={styles.flexGap}>
              <SkeletonLoader width="56%" height={14} borderRadius={4} />
              <SkeletonLoader width="42%" height={11} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
            <SkeletonLoader width={66} height={15} borderRadius={4} />
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 13. Store Information 5-Card Page (Owner, Store, Address, Bank, GST cards)
export const FullPageStoreInfoSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      {Array.from({ length: 5 }).map((_, idx) => (
        <SkelCard key={idx} style={{ padding: 16 }}>
          <View style={styles.rowCenter}>
            <SkeletonLoader width={44} height={44} borderRadius={12} />
            <View style={styles.flexGap}>
              <SkeletonLoader width="48%" height={16} borderRadius={4} />
              <SkeletonLoader width="72%" height={12} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
            <SkeletonLoader width={56} height={30} borderRadius={8} />
          </View>
          <View style={[styles.divider, { backgroundColor: colors.borderLight }]} />
          <SkeletonLoader width="82%" height={13} borderRadius={4} />
          <SkeletonLoader width="64%" height={13} borderRadius={4} style={{ marginTop: 7 }} />
          <SkeletonLoader width="48%" height={13} borderRadius={4} style={{ marginTop: 7 }} />
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 14. Sales / Invoices History List (Search + 8 Invoice cards)
export const FullPageSalesListSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <SkeletonLoader width="100%" height={44} borderRadius={12} style={{ marginBottom: 12 }} />
      {Array.from({ length: 8 }).map((_, idx) => (
        <SkelCard key={idx}>
          <View style={styles.rowBetween}>
            <View style={{ flex: 1 }}>
              <SkeletonLoader width="48%" height={15} borderRadius={4} />
              <SkeletonLoader width="62%" height={12} borderRadius={4} style={{ marginTop: 6 }} />
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <SkeletonLoader width={70} height={16} borderRadius={4} />
              <SkeletonLoader width={54} height={20} borderRadius={10} style={{ marginTop: 6 }} />
            </View>
          </View>
        </SkelCard>
      ))}
    </ScrollView>
  );
};

// 15. Account / Profile Page (Avatar hero + 7 detail rows)
export const FullPageAccountProfileSkeleton: React.FC = () => {
  const { colors } = useTheme();
  return (
    <ScrollView
      style={[styles.page, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollPad}
      showsVerticalScrollIndicator={false}
    >
      <SkelCard style={{ alignItems: 'center', paddingVertical: 22 }}>
        <SkeletonLoader width={78} height={78} borderRadius={39} />
        <SkeletonLoader width="46%" height={18} borderRadius={5} style={{ marginTop: 12 }} />
        <SkeletonLoader width="36%" height={12} borderRadius={4} style={{ marginTop: 6 }} />
      </SkelCard>
      <SkelCard>
        {Array.from({ length: 7 }).map((_, i) => (
          <View key={i} style={[styles.rowBetween, { paddingVertical: 11 }]}>
            <SkeletonLoader width="34%" height={13} borderRadius={4} />
            <SkeletonLoader width="48%" height={13} borderRadius={4} />
          </View>
        ))}
      </SkelCard>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  page: {
    flex: 1,
  },
  scrollPad: {
    padding: 16,
    paddingBottom: 32,
  },
  card: {
    padding: 14,
    marginBottom: 10,
    borderRadius: 12,
  },
  kpiRowCard: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
    paddingVertical: 14,
  },
  kpiCol: {
    flex: 1,
    alignItems: 'center',
  },
  rowCenter: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  rowBetween: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  flexGap: {
    flex: 1,
    marginLeft: 12,
  },
  cardFooterRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: 12,
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: 'rgba(148,163,184,0.18)',
  },
  threeColRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 8,
    marginTop: 10,
  },
  threeColCard: {
    flex: 1,
    padding: 10,
  },
  chipRow: {
    flexDirection: 'row',
    gap: 8,
    marginBottom: 12,
  },
  divider: {
    height: 1,
    marginVertical: 12,
  },
  bottomBar: {
    padding: 14,
    borderTopWidth: 1,
  },
  twoColGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: 10,
    marginTop: 12,
  },
  gridItem: {
    width: '48%',
    borderWidth: 1,
    borderRadius: 10,
    padding: 10,
  },
  kpiGridCard: {
    width: '48%',
    padding: 12,
    marginBottom: 2,
  },
});
