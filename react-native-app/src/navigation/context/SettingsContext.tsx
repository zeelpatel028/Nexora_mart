import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import storage from '../../api/storage';
import apiClient from '../../api/apiClient';

export interface InvoicePreferences {
  template_id: string;
  accent_color?: string;
  show_store_address: boolean;
  show_owner_contact: boolean;
  show_gst: boolean;
  show_bank_details: boolean;
  show_khata_balance: boolean;
  footer_note: string;
}

export const DEFAULT_INVOICE_PREFERENCES: InvoicePreferences = {
  template_id: 'modern_orange',
  accent_color: '#F57C00',
  show_store_address: true,
  show_owner_contact: true,
  show_gst: true,
  show_bank_details: false,
  show_khata_balance: true,
  footer_note: 'Thank you for shopping with us!',
};

interface SettingsContextType {
  theme: 'light' | 'dark' | 'system';
  language: string;
  currency: string;
  currencySymbol: string;
  billSoundEnabled: boolean;
  invoiceTemplate: string;
  invoicePreferences: InvoicePreferences;
  setTheme: (t: 'light' | 'dark' | 'system') => Promise<void>;
  setLanguage: (l: string) => Promise<void>;
  setCurrency: (c: string) => Promise<void>;
  setBillSoundEnabled: (enabled: boolean) => Promise<void>;
  setInvoiceTemplate: (template: string) => Promise<void>;
  setInvoicePreferences: (prefs: Partial<InvoicePreferences>) => Promise<void>;
  syncInvoiceSettingsFromBackend: () => Promise<void>;
  resetSessionSettings: () => Promise<void>;
  playBillSound: () => void;
}

const SettingsContext = createContext<SettingsContextType>({
  theme: 'system',
  language: 'en',
  currency: 'INR',
  currencySymbol: '₹',
  billSoundEnabled: true,
  invoiceTemplate: 'modern_orange',
  invoicePreferences: DEFAULT_INVOICE_PREFERENCES,
  setTheme: async () => {},
  setLanguage: async () => {},
  setCurrency: async () => {},
  setBillSoundEnabled: async () => {},
  setInvoiceTemplate: async () => {},
  setInvoicePreferences: async () => {},
  syncInvoiceSettingsFromBackend: async () => {},
  resetSessionSettings: async () => {},
  playBillSound: () => {},
});

const readJson = async <T,>(key: string, fallback: T): Promise<T> => {
  try {
    const raw = await storage.getItem(key);
    return raw !== null ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
};

const writeJson = async (key: string, val: any): Promise<void> => {
  try {
    await storage.setItem(key, JSON.stringify(val));
  } catch {}
};

export const SettingsProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [theme, setThemeState] = useState<'light' | 'dark' | 'system'>('system');
  const [language, setLanguageState] = useState<string>('en');
  const [currency, setCurrencyState] = useState<string>('INR');
  const [currencySymbol, setCurrencySymbol] = useState<string>('₹');
  const [billSoundEnabled, setBillSoundState] = useState<boolean>(true);
  const [invoiceTemplate, setInvoiceTemplateState] = useState<string>('modern_orange');
  const [invoicePreferences, setInvoicePreferencesState] = useState<InvoicePreferences>(
    DEFAULT_INVOICE_PREFERENCES,
  );

  useEffect(() => {
    const initSettings = async () => {
      try {
        const savedTheme = await readJson('setting_theme', 'system');
        const savedLang = await readJson('setting_lang', 'en');
        const savedCurr = await readJson('tulsimart_currency', 'INR');
        const savedSound = await readJson('setting_bill_sound', true);
        const savedTpl = await readJson('setting_inv_template', 'modern_orange');
        const savedPrefs = await readJson<InvoicePreferences>(
          'setting_inv_prefs',
          DEFAULT_INVOICE_PREFERENCES,
        );

        setThemeState(savedTheme as any);
        setLanguageState(savedLang);
        setCurrencyState(savedCurr);
        setCurrencySymbol(savedCurr === 'USD' ? '$' : savedCurr === 'EUR' ? '€' : '₹');
        setBillSoundState(savedSound);
        setInvoiceTemplateState(savedPrefs.template_id || savedTpl || 'modern_orange');
        setInvoicePreferencesState({
          ...DEFAULT_INVOICE_PREFERENCES,
          ...savedPrefs,
          template_id: savedPrefs.template_id || savedTpl || 'modern_orange',
        });
      } catch (err) {
        console.warn('SettingsContext initialization warning:', err);
      }
    };
    initSettings();
  }, []);

  const syncInvoiceSettingsFromBackend = useCallback(async () => {
    try {
      const token = await storage.getAuthToken();
      if (!token) return;
      const res: any = await apiClient.get('/settings/invoice-template');
      const data = res?.data ?? res;
      if (data && data.template_id) {
        const merged: InvoicePreferences = {
          template_id: String(data.template_id || 'modern_orange'),
          accent_color: typeof data.accent_color === 'string' && data.accent_color
            ? data.accent_color
            : DEFAULT_INVOICE_PREFERENCES.accent_color,
          show_store_address: data.show_store_address !== false,
          show_owner_contact: data.show_owner_contact !== false,
          show_gst: data.show_gst !== false,
          show_bank_details: Boolean(data.show_bank_details),
          show_khata_balance: data.show_khata_balance !== false,
          footer_note: typeof data.footer_note === 'string'
            ? data.footer_note
            : DEFAULT_INVOICE_PREFERENCES.footer_note,
        };
        setInvoiceTemplateState(merged.template_id);
        setInvoicePreferencesState(merged);
        await writeJson('setting_inv_template', merged.template_id);
        await writeJson('setting_inv_prefs', merged);
      }
    } catch {
      // Keep local fallback cleanly if offline
    }
  }, []);

  const resetSessionSettings = useCallback(async () => {
    setInvoiceTemplateState('modern_orange');
    setInvoicePreferencesState(DEFAULT_INVOICE_PREFERENCES);
    await writeJson('setting_inv_template', 'modern_orange');
    await writeJson('setting_inv_prefs', DEFAULT_INVOICE_PREFERENCES);
    await storage.removeItem('nmart_account_details');
  }, []);

  const setTheme = async (t: 'light' | 'dark' | 'system') => {
    setThemeState(t);
    await writeJson('setting_theme', t);
  };

  const setLanguage = async (l: string) => {
    setLanguageState(l);
    await writeJson('setting_lang', l);
  };

  const setCurrency = async (c: string) => {
    setCurrencyState(c);
    const sym = c === 'USD' ? '$' : c === 'EUR' ? '€' : '₹';
    setCurrencySymbol(sym);
    await writeJson('tulsimart_currency', c);
  };

  const setBillSoundEnabled = async (enabled: boolean) => {
    setBillSoundState(enabled);
    await writeJson('setting_bill_sound', enabled);
  };

  const setInvoicePreferences = async (partial: Partial<InvoicePreferences>) => {
    const nextPrefs: InvoicePreferences = {
      ...invoicePreferences,
      ...partial,
      template_id: partial.template_id || invoicePreferences.template_id || 'modern_orange',
    };
    setInvoiceTemplateState(nextPrefs.template_id);
    setInvoicePreferencesState(nextPrefs);
    await writeJson('setting_inv_template', nextPrefs.template_id);
    await writeJson('setting_inv_prefs', nextPrefs);

    const token = await storage.getAuthToken();
    if (token) {
      await apiClient.put('/settings/invoice-template', nextPrefs);
    }
  };

  const setInvoiceTemplate = async (template: string) => {
    await setInvoicePreferences({ template_id: template });
  };

  const playBillSound = () => {
    if (!billSoundEnabled) return;
    console.log('[SOUND]: Ding! Payment received chime.');
  };

  return (
    <SettingsContext.Provider
      value={{
        theme,
        language,
        currency,
        currencySymbol,
        billSoundEnabled,
        invoiceTemplate,
        invoicePreferences,
        setTheme,
        setLanguage,
        setCurrency,
        setBillSoundEnabled,
        setInvoiceTemplate,
        setInvoicePreferences,
        syncInvoiceSettingsFromBackend,
        resetSessionSettings,
        playBillSound,
      }}
    >
      {children}
    </SettingsContext.Provider>
  );
};

export const useSettings = () => useContext(SettingsContext);
export default SettingsContext;
