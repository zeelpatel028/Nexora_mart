import React, { useState, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Modal,
  RefreshControl,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { useTheme } from '../../grocery/grocery_components/hooks/useTheme';
import { useFocusEffect } from '../../grocery/grocery_components/hooks/useFocusEffect';
import { useStore } from '../../navigation/context/StoreContext';
import { useToast } from '../common/ToastProvider';
import AppHeader from '../../grocery/grocery_components/components/layout/AppHeader';
import AppCard from '../../grocery/grocery_components/components/common/AppCard';
import AppButton from '../../grocery/grocery_components/components/common/AppButton';
import AppInput from '../../grocery/grocery_components/components/common/AppInput';
import AppIcon, { IconName } from '../../grocery/grocery_components/components/icons/AppIcon';
import { FullPageStoreInfoSkeleton } from '../skeletons/FullPageSkeletons';

export type StoreInfoSectionKey = 'owner' | 'store' | 'address' | 'bank' | 'gst';

export interface StoreInfoPayload {
  basic_store_info: {
    store_name: string;
    store_code: string;
    store_type: string;
    store_category: string;
    store_description: string;
  };
  store_owner_details: {
    owner_name: string;
    owner_email: string;
    owner_phone: string;
    alternate_phone: string;
    owner_address: string;
  };
  store_address_details: {
    address_line1: string;
    address_line2: string;
    landmark: string;
    city: string;
    state: string;
    district: string;
    country: string;
    pincode: string;
  };
  bank_details: {
    account_holder_name: string;
    bank_name: string;
    account_number: string;
    ifsc_code: string;
    branch_name: string;
    upi_id: string;
  };
  business_details: {
    legal_name: string;
    gst_number: string;
    pan_number: string;
    tax_type: string;
    business_registration_number: string;
    business_email: string;
    business_phone: string;
    default_tax_rate: string;
  };
}

const EMPTY_STORE_INFO: StoreInfoPayload = {
  basic_store_info: {
    store_name: '',
    store_code: '',
    store_type: '',
    store_category: '',
    store_description: '',
  },
  store_owner_details: {
    owner_name: '',
    owner_email: '',
    owner_phone: '',
    alternate_phone: '',
    owner_address: '',
  },
  store_address_details: {
    address_line1: '',
    address_line2: '',
    landmark: '',
    city: '',
    state: '',
    district: '',
    country: '',
    pincode: '',
  },
  bank_details: {
    account_holder_name: '',
    bank_name: '',
    account_number: '',
    ifsc_code: '',
    branch_name: '',
    upi_id: '',
  },
  business_details: {
    legal_name: '',
    gst_number: '',
    pan_number: '',
    tax_type: '',
    business_registration_number: '',
    business_email: '',
    business_phone: '',
    default_tax_rate: '',
  },
};

const str = (v: any): string => (v === null || v === undefined ? '' : String(v));

const mapServerToStoreInfo = (raw: any): StoreInfoPayload => {
  const b = raw?.basic_store_info || {};
  const o = raw?.store_owner_details || {};
  const a = raw?.store_address_details || {};
  const bk = raw?.bank_details || {};
  const g = raw?.business_details || {};

  return {
    basic_store_info: {
      store_name: str(b.store_name),
      store_code: str(b.store_code),
      store_type: str(b.store_type),
      store_category: str(b.store_category),
      store_description: str(b.store_description),
    },
    store_owner_details: {
      owner_name: str(o.owner_name),
      owner_email: str(o.owner_email),
      owner_phone: str(o.owner_phone),
      alternate_phone: str(o.alternate_phone),
      owner_address: str(o.owner_address),
    },
    store_address_details: {
      address_line1: str(a.address_line1),
      address_line2: str(a.address_line2),
      landmark: str(a.landmark),
      city: str(a.city),
      state: str(a.state),
      district: str(a.district),
      country: str(a.country),
      pincode: str(a.pincode),
    },
    bank_details: {
      account_holder_name: str(bk.account_holder_name),
      bank_name: str(bk.bank_name),
      account_number: str(bk.account_number),
      ifsc_code: str(bk.ifsc_code),
      branch_name: str(bk.branch_name),
      upi_id: str(bk.upi_id),
    },
    business_details: {
      legal_name: str(g.legal_name),
      gst_number: str(g.gst_number),
      pan_number: str(g.pan_number),
      tax_type: str(g.tax_type),
      business_registration_number: str(g.business_registration_number),
      business_email: str(g.business_email),
      business_phone: str(g.business_phone),
      default_tax_rate:
        g.default_tax_rate !== null && g.default_tax_rate !== undefined && g.default_tax_rate !== ''
          ? str(g.default_tax_rate)
          : '',
    },
  };
};

interface StoreInfoViewProps {
  storeService: {
    getStoreInfo: () => Promise<any>;
    updateStoreInfo: (payload: any) => Promise<any>;
  };
  initialSection?: StoreInfoSectionKey | null;
}

const SECTION_CARDS: Array<{
  key: StoreInfoSectionKey;
  title: string;
  subtitle: string;
  icon: IconName;
  tint: string;
  iconColor: string;
}> = [
  {
    key: 'owner',
    title: 'Owner Details',
    subtitle: 'Primary owner name, phone & email',
    icon: 'user',
    tint: '#FFF3E0',
    iconColor: '#F57C00',
  },
  {
    key: 'store',
    title: 'Store Details',
    subtitle: 'Shop display name, code & category',
    icon: 'store',
    tint: '#FFEDD5',
    iconColor: '#EA580C',
  },
  {
    key: 'address',
    title: 'Address',
    subtitle: 'Shop street address, city, state & pincode',
    icon: 'mapPin',
    tint: '#E0F2FE',
    iconColor: '#0284C7',
  },
  {
    key: 'bank',
    title: 'Bank Details',
    subtitle: 'Bank account, IFSC & UPI ID for invoices',
    icon: 'CreditCard',
    tint: '#DCFCE7',
    iconColor: '#16A34A',
  },
  {
    key: 'gst',
    title: 'GST & Tax',
    subtitle: 'GSTIN, PAN, legal name & default tax rate',
    icon: 'file',
    tint: '#F3E8FF',
    iconColor: '#7C3AED',
  },
];

export const StoreInfoView: React.FC<StoreInfoViewProps> = ({
  storeService,
  initialSection = null,
}) => {
  const { colors, isDark } = useTheme();
  const { refreshStore } = useStore();
  const { showToast } = useToast();

  const [info, setInfo] = useState<StoreInfoPayload>(EMPTY_STORE_INFO);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [activeSection, setActiveSection] = useState<StoreInfoSectionKey | null>(initialSection);
  const [saving, setSaving] = useState(false);

  // Per-section draft states (never prefilled with dummy data)
  const [ownerDraft, setOwnerDraft] = useState(EMPTY_STORE_INFO.store_owner_details);
  const [storeDraft, setStoreDraft] = useState(EMPTY_STORE_INFO.basic_store_info);
  const [addressDraft, setAddressDraft] = useState(EMPTY_STORE_INFO.store_address_details);
  const [bankDraft, setBankDraft] = useState(EMPTY_STORE_INFO.bank_details);
  const [gstDraft, setGstDraft] = useState(EMPTY_STORE_INFO.business_details);

  const loadStoreInfo = useCallback(async (showSpinner = true) => {
    try {
      if (showSpinner) setLoading(true);
      const res = await storeService.getStoreInfo();
      const mapped = mapServerToStoreInfo(res);
      setInfo(mapped);
    } catch (err: any) {
      showToast(
        err?.response?.data?.detail || err?.message || 'Failed to load store information.',
        'error',
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [storeService, showToast]);

  useFocusEffect(
    useCallback(() => {
      loadStoreInfo(true);
    }, [loadStoreInfo]),
  );

  const openEditor = (section: StoreInfoSectionKey) => {
    setOwnerDraft({ ...info.store_owner_details });
    setStoreDraft({ ...info.basic_store_info });
    setAddressDraft({ ...info.store_address_details });
    setBankDraft({ ...info.bank_details });
    setGstDraft({ ...info.business_details });
    setActiveSection(section);
  };

  const validateAndBuildPayload = (): { ok: boolean; error?: string; payload?: any } => {
    if (activeSection === 'owner') {
      if (!ownerDraft.owner_name.trim()) {
        return { ok: false, error: 'Owner Name is required.' };
      }
      const digits = ownerDraft.owner_phone.replace(/\D/g, '');
      if (digits.length < 10) {
        return { ok: false, error: 'Please enter a valid 10-digit Owner Phone number.' };
      }
      if (
        ownerDraft.owner_email.trim() &&
        !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(ownerDraft.owner_email.trim())
      ) {
        return { ok: false, error: 'Please enter a valid Owner Email address.' };
      }
      return {
        ok: true,
        payload: {
          store_owner_details: {
            owner_name: ownerDraft.owner_name.trim(),
            owner_phone: ownerDraft.owner_phone.trim(),
            owner_email: ownerDraft.owner_email.trim(),
            alternate_phone: ownerDraft.alternate_phone.trim(),
            owner_address: ownerDraft.owner_address.trim(),
          },
        },
      };
    }

    if (activeSection === 'store') {
      if (!storeDraft.store_name.trim()) {
        return { ok: false, error: 'Store Name is required.' };
      }
      return {
        ok: true,
        payload: {
          basic_store_info: {
            store_name: storeDraft.store_name.trim(),
            store_code: storeDraft.store_code.trim(),
            store_category: storeDraft.store_category.trim(),
            store_description: storeDraft.store_description.trim(),
          },
        },
      };
    }

    if (activeSection === 'address') {
      if (!addressDraft.address_line1.trim()) {
        return { ok: false, error: 'Address Line 1 is required.' };
      }
      if (!addressDraft.city.trim()) {
        return { ok: false, error: 'City is required.' };
      }
      if (!addressDraft.state.trim()) {
        return { ok: false, error: 'State is required.' };
      }
      if (!addressDraft.pincode.trim()) {
        return { ok: false, error: 'Pincode is required.' };
      }
      if (!/^\d{5,8}$/.test(addressDraft.pincode.trim())) {
        return { ok: false, error: 'Please enter a valid numeric Pincode.' };
      }
      return {
        ok: true,
        payload: {
          store_address_details: {
            address_line1: addressDraft.address_line1.trim(),
            address_line2: addressDraft.address_line2.trim(),
            landmark: addressDraft.landmark.trim(),
            city: addressDraft.city.trim(),
            state: addressDraft.state.trim(),
            district: addressDraft.district.trim(),
            country: addressDraft.country.trim(),
            pincode: addressDraft.pincode.trim(),
          },
        },
      };
    }

    if (activeSection === 'bank') {
      if (!bankDraft.account_holder_name.trim()) {
        return { ok: false, error: 'Account Holder Name is required.' };
      }
      if (!bankDraft.bank_name.trim()) {
        return { ok: false, error: 'Bank Name is required.' };
      }
      const acct = bankDraft.account_number.trim();
      const upi = bankDraft.upi_id.trim();
      if (!acct && !upi) {
        return { ok: false, error: 'Enter either an Account Number or a UPI ID.' };
      }
      if (bankDraft.ifsc_code.trim() && bankDraft.ifsc_code.trim().length < 6) {
        return { ok: false, error: 'Please enter a valid IFSC Code.' };
      }
      return {
        ok: true,
        payload: {
          bank_details: {
            account_holder_name: bankDraft.account_holder_name.trim(),
            bank_name: bankDraft.bank_name.trim(),
            account_number: acct,
            ifsc_code: bankDraft.ifsc_code.trim().toUpperCase(),
            branch_name: bankDraft.branch_name.trim(),
            upi_id: upi,
          },
        },
      };
    }

    if (activeSection === 'gst') {
      const gst = gstDraft.gst_number.trim().toUpperCase();
      const pan = gstDraft.pan_number.trim().toUpperCase();
      if (gst && gst.length !== 15) {
        return { ok: false, error: 'GSTIN must be 15 characters.' };
      }
      if (pan && pan.length !== 10) {
        return { ok: false, error: 'PAN Number must be 10 characters.' };
      }
      const taxNum = gstDraft.default_tax_rate.trim()
        ? Number(gstDraft.default_tax_rate.trim())
        : null;
      if (taxNum !== null && (isNaN(taxNum) || taxNum < 0 || taxNum > 100)) {
        return { ok: false, error: 'Default tax rate must be between 0 and 100.' };
      }
      return {
        ok: true,
        payload: {
          business_details: {
            legal_name: gstDraft.legal_name.trim(),
            gst_number: gst,
            pan_number: pan,
            tax_type: gstDraft.tax_type.trim(),
            business_registration_number: gstDraft.business_registration_number.trim(),
            business_email: gstDraft.business_email.trim(),
            business_phone: gstDraft.business_phone.trim(),
            default_tax_rate: taxNum,
          },
        },
      };
    }

    return { ok: false, error: 'No section selected.' };
  };

  const handleSaveSection = async () => {
    const check = validateAndBuildPayload();
    if (!check.ok) {
      showToast(check.error || 'Please check the required fields.', 'error');
      return;
    }

    setSaving(true);
    try {
      const updated = await storeService.updateStoreInfo(check.payload);
      setInfo(mapServerToStoreInfo(updated));
      await refreshStore();
      const savedTitle = SECTION_CARDS.find((c) => c.key === activeSection)?.title || 'Details';
      setActiveSection(null);
      showToast(`${savedTitle} saved successfully.`, 'success');
    } catch (err: any) {
      showToast(
        err?.response?.data?.detail || err?.message || 'Failed to save changes.',
        'error',
      );
    } finally {
      setSaving(false);
    }
  };

  const renderSectionSummary = (key: StoreInfoSectionKey): string[] => {
    if (key === 'owner') {
      const o = info.store_owner_details;
      return [
        o.owner_name ? `Name: ${o.owner_name}` : '',
        o.owner_phone ? `Phone: ${o.owner_phone}` : '',
        o.owner_email ? `Email: ${o.owner_email}` : '',
      ].filter(Boolean);
    }
    if (key === 'store') {
      const s = info.basic_store_info;
      return [
        s.store_name ? `Store: ${s.store_name}` : '',
        s.store_code ? `Code: ${s.store_code}` : '',
        s.store_category ? `Category: ${s.store_category}` : '',
        s.store_type ? `Type: ${s.store_type.toUpperCase()}` : '',
      ].filter(Boolean);
    }
    if (key === 'address') {
      const a = info.store_address_details;
      const line = [a.address_line1, a.address_line2].filter(Boolean).join(', ');
      const loc = [a.city, a.state, a.pincode].filter(Boolean).join(', ');
      return [line, loc].filter(Boolean);
    }
    if (key === 'bank') {
      const b = info.bank_details;
      const maskedAcc =
        b.account_number && b.account_number.length > 4
          ? `A/c: ****${b.account_number.slice(-4)}`
          : b.account_number
            ? `A/c: ${b.account_number}`
            : '';
      return [
        b.bank_name ? `Bank: ${b.bank_name}` : '',
        b.account_holder_name ? `Holder: ${b.account_holder_name}` : '',
        maskedAcc,
        b.ifsc_code ? `IFSC: ${b.ifsc_code}` : '',
        b.upi_id ? `UPI: ${b.upi_id}` : '',
      ].filter(Boolean);
    }
    const g = info.business_details;
    return [
      g.gst_number ? `GSTIN: ${g.gst_number}` : '',
      g.pan_number ? `PAN: ${g.pan_number}` : '',
      g.legal_name ? `Legal Name: ${g.legal_name}` : '',
      g.default_tax_rate !== '' ? `Default Tax: ${g.default_tax_rate}%` : '',
    ].filter(Boolean);
  };

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <AppHeader
        title="Store Information"
        subtitle="Manage owner, shop, address, bank & tax details"
        showBack
      />

      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              loadStoreInfo(false);
            }}
            colors={['#F57C00']}
          />
        }
      >
        {loading && !refreshing ? (
          <View style={{ margin: -16 }}>
            <FullPageStoreInfoSkeleton />
          </View>
        ) : SECTION_CARDS.map((card) => {
          const lines = renderSectionSummary(card.key);
          const hasData = lines.length > 0;
          return (
            <TouchableOpacity
              key={card.key}
              activeOpacity={0.85}
              onPress={() => openEditor(card.key)}
            >
              <AppCard style={styles.sectionCard}>
                <View style={styles.cardTopRow}>
                  <View
                    style={[
                      styles.iconWrap,
                      { backgroundColor: isDark ? '#2D241C' : card.tint },
                    ]}
                  >
                    <AppIcon name={card.icon} size={22} color={card.iconColor} />
                  </View>

                  <View style={styles.cardTitleCol}>
                    <Text style={[styles.cardTitle, { color: colors.textPrimary }]}>
                      {card.title}
                    </Text>
                    <Text style={[styles.cardSubtitle, { color: colors.textSecondary }]}>
                      {card.subtitle}
                    </Text>
                  </View>

                  <TouchableOpacity
                    style={[
                      styles.editBtn,
                      {
                        backgroundColor: isDark ? '#3D240E' : '#FFF3E0',
                        borderColor: '#F57C00',
                      },
                    ]}
                    onPress={() => openEditor(card.key)}
                  >
                    <AppIcon name="edit" size={14} color="#F57C00" />
                    <Text style={styles.editBtnText}>{hasData ? 'Edit' : 'Add'}</Text>
                  </TouchableOpacity>
                </View>

                <View
                  style={[
                    styles.summaryBox,
                    {
                      backgroundColor: isDark ? '#1E293B' : '#FFFBF7',
                      borderColor: isDark ? '#334155' : '#F3E8DD',
                    },
                  ]}
                >
                  {loading ? (
                    <Text style={[styles.emptyHint, { color: colors.textSecondary }]}>
                      Loading saved details...
                    </Text>
                  ) : hasData ? (
                    lines.map((line, i) => (
                      <Text
                        key={i}
                        style={[styles.summaryLine, { color: colors.textPrimary }]}
                      >
                        {line}
                      </Text>
                    ))
                  ) : (
                    <Text style={[styles.emptyHint, { color: colors.textSecondary }]}>
                      No {card.title.toLowerCase()} added yet. Tap {hasData ? 'Edit' : 'Add'} to fill in.
                    </Text>
                  )}
                </View>
              </AppCard>
            </TouchableOpacity>
          );
        })}

        <View style={{ height: 32 }} />
      </ScrollView>

      {/* Section Edit Modal */}
      <Modal
        visible={activeSection !== null}
        transparent
        animationType="slide"
        onRequestClose={() => setActiveSection(null)}
      >
        <KeyboardAvoidingView
          behavior={Platform.OS === 'ios' ? 'padding' : undefined}
          style={styles.modalOverlay}
        >
          <View style={[styles.modalCard, { backgroundColor: colors.card }]}>
            <View style={styles.modalHeader}>
              <Text style={[styles.modalTitle, { color: colors.textPrimary }]}>
                {SECTION_CARDS.find((c) => c.key === activeSection)?.title || 'Edit Information'}
              </Text>
              <TouchableOpacity
                style={styles.closeBtn}
                onPress={() => setActiveSection(null)}
              >
                <AppIcon name="X" size={20} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>

            <ScrollView
              showsVerticalScrollIndicator={false}
              contentContainerStyle={styles.modalFormBody}
            >
              {activeSection === 'owner' && (
                <>
                  <AppInput
                    label="Owner Name *"
                    placeholder="Enter owner full name"
                    value={ownerDraft.owner_name}
                    onChangeText={(t) => setOwnerDraft((p) => ({ ...p, owner_name: t }))}
                  />
                  <AppInput
                    label="Owner Phone *"
                    placeholder="Enter 10-digit mobile number"
                    keyboardType="phone-pad"
                    value={ownerDraft.owner_phone}
                    onChangeText={(t) => setOwnerDraft((p) => ({ ...p, owner_phone: t }))}
                  />
                  <AppInput
                    label="Owner Email"
                    placeholder="Enter email address"
                    keyboardType="email-address"
                    autoCapitalize="none"
                    value={ownerDraft.owner_email}
                    onChangeText={(t) => setOwnerDraft((p) => ({ ...p, owner_email: t }))}
                  />
                  <AppInput
                    label="Alternate Phone"
                    placeholder="Optional alternate phone"
                    keyboardType="phone-pad"
                    value={ownerDraft.alternate_phone}
                    onChangeText={(t) => setOwnerDraft((p) => ({ ...p, alternate_phone: t }))}
                  />
                  <AppInput
                    label="Owner Address"
                    placeholder="Optional residential address"
                    value={ownerDraft.owner_address}
                    onChangeText={(t) => setOwnerDraft((p) => ({ ...p, owner_address: t }))}
                  />
                </>
              )}

              {activeSection === 'store' && (
                <>
                  <AppInput
                    label="Store Name *"
                    placeholder="Enter shop / business display name"
                    value={storeDraft.store_name}
                    onChangeText={(t) => setStoreDraft((p) => ({ ...p, store_name: t }))}
                  />
                  <AppInput
                    label="Store Code"
                    placeholder="Optional internal shop code"
                    value={storeDraft.store_code}
                    onChangeText={(t) => setStoreDraft((p) => ({ ...p, store_code: t }))}
                  />
                  <AppInput
                    label="Store Category"
                    placeholder="e.g., Retail, Supermarket, Boutique"
                    value={storeDraft.store_category}
                    onChangeText={(t) => setStoreDraft((p) => ({ ...p, store_category: t }))}
                  />
                  <AppInput
                    label="Store Description"
                    placeholder="Short description or tagline"
                    multiline
                    value={storeDraft.store_description}
                    onChangeText={(t) => setStoreDraft((p) => ({ ...p, store_description: t }))}
                  />
                </>
              )}

              {activeSection === 'address' && (
                <>
                  <AppInput
                    label="Address Line 1 *"
                    placeholder="Shop number, building, street"
                    value={addressDraft.address_line1}
                    onChangeText={(t) => setAddressDraft((p) => ({ ...p, address_line1: t }))}
                  />
                  <AppInput
                    label="Address Line 2"
                    placeholder="Area, market or locality"
                    value={addressDraft.address_line2}
                    onChangeText={(t) => setAddressDraft((p) => ({ ...p, address_line2: t }))}
                  />
                  <AppInput
                    label="Landmark"
                    placeholder="Nearby landmark (optional)"
                    value={addressDraft.landmark}
                    onChangeText={(t) => setAddressDraft((p) => ({ ...p, landmark: t }))}
                  />
                  <AppInput
                    label="City *"
                    placeholder="Enter city"
                    value={addressDraft.city}
                    onChangeText={(t) => setAddressDraft((p) => ({ ...p, city: t }))}
                  />
                  <AppInput
                    label="State *"
                    placeholder="Enter state"
                    value={addressDraft.state}
                    onChangeText={(t) => setAddressDraft((p) => ({ ...p, state: t }))}
                  />
                  <AppInput
                    label="Pincode *"
                    placeholder="Enter pincode"
                    keyboardType="numeric"
                    value={addressDraft.pincode}
                    onChangeText={(t) => setAddressDraft((p) => ({ ...p, pincode: t }))}
                  />
                </>
              )}

              {activeSection === 'bank' && (
                <>
                  <AppInput
                    label="Account Holder Name *"
                    placeholder="Enter name on bank account"
                    value={bankDraft.account_holder_name}
                    onChangeText={(t) =>
                      setBankDraft((p) => ({ ...p, account_holder_name: t }))
                    }
                  />
                  <AppInput
                    label="Bank Name *"
                    placeholder="Enter bank name"
                    value={bankDraft.bank_name}
                    onChangeText={(t) => setBankDraft((p) => ({ ...p, bank_name: t }))}
                  />
                  <AppInput
                    label="Account Number"
                    placeholder="Enter bank account number"
                    keyboardType="numeric"
                    value={bankDraft.account_number}
                    onChangeText={(t) => setBankDraft((p) => ({ ...p, account_number: t }))}
                  />
                  <AppInput
                    label="IFSC Code"
                    placeholder="e.g., SBIN0001234"
                    autoCapitalize="characters"
                    value={bankDraft.ifsc_code}
                    onChangeText={(t) => setBankDraft((p) => ({ ...p, ifsc_code: t }))}
                  />
                  <AppInput
                    label="Branch Name"
                    placeholder="Enter branch name (optional)"
                    value={bankDraft.branch_name}
                    onChangeText={(t) => setBankDraft((p) => ({ ...p, branch_name: t }))}
                  />
                  <AppInput
                    label="UPI ID"
                    placeholder="e.g., merchant@upi"
                    autoCapitalize="none"
                    value={bankDraft.upi_id}
                    onChangeText={(t) => setBankDraft((p) => ({ ...p, upi_id: t }))}
                  />
                </>
              )}

              {activeSection === 'gst' && (
                <>
                  <AppInput
                    label="Legal Business Name"
                    placeholder="Registered legal name (optional)"
                    value={gstDraft.legal_name}
                    onChangeText={(t) => setGstDraft((p) => ({ ...p, legal_name: t }))}
                  />
                  <AppInput
                    label="GST Number (GSTIN)"
                    placeholder="15-character GSTIN (optional)"
                    autoCapitalize="characters"
                    maxLength={15}
                    value={gstDraft.gst_number}
                    onChangeText={(t) => setGstDraft((p) => ({ ...p, gst_number: t }))}
                  />
                  <AppInput
                    label="PAN Number"
                    placeholder="10-character PAN (optional)"
                    autoCapitalize="characters"
                    maxLength={10}
                    value={gstDraft.pan_number}
                    onChangeText={(t) => setGstDraft((p) => ({ ...p, pan_number: t }))}
                  />
                  <AppInput
                    label="Tax Registration Type"
                    placeholder="e.g., Regular, Composition, Unregistered"
                    value={gstDraft.tax_type}
                    onChangeText={(t) => setGstDraft((p) => ({ ...p, tax_type: t }))}
                  />
                  <AppInput
                    label="Default Tax Rate (%)"
                    placeholder="e.g., 5 or 18 (optional)"
                    keyboardType="numeric"
                    value={gstDraft.default_tax_rate}
                    onChangeText={(t) => setGstDraft((p) => ({ ...p, default_tax_rate: t }))}
                  />
                </>
              )}
            </ScrollView>

            <View style={styles.modalFooter}>
              <AppButton
                title="Cancel"
                variant="outline"
                onPress={() => setActiveSection(null)}
                style={{ flex: 1 }}
              />
              <AppButton
                title="Save Changes"
                variant="primary"
                loading={saving}
                onPress={handleSaveSection}
                style={{ flex: 1.4 }}
              />
            </View>
          </View>
        </KeyboardAvoidingView>
      </Modal>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1 },
  scrollContent: {
    padding: 16,
    gap: 14,
  },
  sectionCard: {
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#FED7AA',
  },
  cardTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  iconWrap: {
    width: 44,
    height: 44,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  cardTitleCol: {
    flex: 1,
  },
  cardTitle: {
    fontSize: 16,
    fontWeight: '700',
  },
  cardSubtitle: {
    fontSize: 12,
    marginTop: 2,
  },
  editBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 10,
    borderWidth: 1,
  },
  editBtnText: {
    fontSize: 13,
    fontWeight: '700',
    color: '#F57C00',
  },
  summaryBox: {
    marginTop: 12,
    padding: 12,
    borderRadius: 12,
    borderWidth: 1,
    gap: 4,
  },
  summaryLine: {
    fontSize: 13,
    fontWeight: '500',
  },
  emptyHint: {
    fontSize: 13,
    fontStyle: 'italic',
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'flex-end',
  },
  modalCard: {
    borderTopLeftRadius: 22,
    borderTopRightRadius: 22,
    maxHeight: '88%',
    paddingHorizontal: 18,
    paddingTop: 18,
    paddingBottom: 24,
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 14,
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: '800',
  },
  closeBtn: {
    padding: 6,
  },
  modalFormBody: {
    gap: 8,
    paddingBottom: 16,
  },
  modalFooter: {
    flexDirection: 'row',
    gap: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#E2E8F0',
  },
});

export default StoreInfoView;
