import { Linking, NativeModules, Platform } from 'react-native';
import apiClient from '../api/apiClient';

const { PdfShareModule } = NativeModules;

const BASE64_CHARS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';

export function bytesToBase64(input: ArrayBuffer | Uint8Array | any): string {
  if (!input) return '';
  if (typeof input === 'string') {
    // Already base64 or binary string
    if (input.startsWith('%PDF-')) {
      const arr = new Uint8Array(input.length);
      for (let i = 0; i < input.length; i++) {
        arr[i] = input.charCodeAt(i) & 0xff;
      }
      return bytesToBase64(arr);
    }
    return input;
  }

  const bytes = input instanceof Uint8Array ? input : new Uint8Array(input);
  let base64 = '';
  const len = bytes.length;

  for (let i = 0; i < len; i += 3) {
    const b1 = bytes[i];
    const b2 = i + 1 < len ? bytes[i + 1] : 0;
    const b3 = i + 2 < len ? bytes[i + 2] : 0;

    const triplet = (b1 << 16) | (b2 << 8) | b3;
    base64 += BASE64_CHARS[(triplet >> 18) & 0x3f];
    base64 += BASE64_CHARS[(triplet >> 12) & 0x3f];
    base64 += i + 1 < len ? BASE64_CHARS[(triplet >> 6) & 0x3f] : '=';
    base64 += i + 2 < len ? BASE64_CHARS[triplet & 0x3f] : '=';
  }

  return base64;
}

export function sanitizeWhatsAppPhone(raw?: string | null): string | null {
  if (!raw || typeof raw !== 'string') return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;

  let digits = trimmed.replace(/[^\d]/g, '');
  if (!digits) return null;

  if (digits.length === 10) {
    digits = `91${digits}`;
  } else if (digits.length === 11 && digits.startsWith('0')) {
    digits = `91${digits.slice(1)}`;
  }

  if (digits.length < 10 || digits.length > 15) {
    return null;
  }
  return digits;
}

export function sanitizeDialPhone(raw?: string | null): string | null {
  if (!raw || typeof raw !== 'string') return null;
  const cleaned = raw.trim().replace(/[^\d+]/g, '');
  const digitsOnly = cleaned.replace(/\D/g, '');
  if (digitsOnly.length < 7 || digitsOnly.length > 15) {
    return null;
  }
  return cleaned;
}

export async function callPhoneNumber(
  rawPhone?: string | null,
): Promise<{ ok: boolean; error?: string }> {
  const dialable = sanitizeDialPhone(rawPhone);
  if (!dialable) {
    return { ok: false, error: 'Phone number is missing or invalid.' };
  }

  const telUrl = `tel:${dialable}`;
  try {
    if (Platform.OS === 'web') {
      await Linking.openURL(telUrl);
      return { ok: true };
    }
    const supported = await Linking.canOpenURL(telUrl);
    if (!supported) {
      return { ok: false, error: 'No phone dialer app is available on this device.' };
    }
    await Linking.openURL(telUrl);
    return { ok: true };
  } catch (err: any) {
    return {
      ok: false,
      error: err?.message || 'Unable to open phone dialer.',
    };
  }
}

export async function openWhatsAppChat(
  rawPhone?: string | null,
  message?: string,
): Promise<{ ok: boolean; error?: string }> {
  const digits = sanitizeWhatsAppPhone(rawPhone);
  if (!digits) {
    return {
      ok: false,
      error: 'A valid 10-digit or international phone number is required to open WhatsApp.',
    };
  }

  const encodedText = encodeURIComponent(message || '');
  const nativeUrl = `whatsapp://send?phone=${digits}&text=${encodedText}`;
  const webUrl = `https://wa.me/${digits}?text=${encodedText}`;

  try {
    if (Platform.OS === 'web') {
      const win: any = (globalThis as any)?.window;
      if (win?.open) {
        win.open(webUrl, '_blank', 'noopener,noreferrer');
      } else {
        await Linking.openURL(webUrl);
      }
      return { ok: true };
    }

    const canOpenNative = await Linking.canOpenURL(nativeUrl);
    if (canOpenNative) {
      await Linking.openURL(nativeUrl);
      return { ok: true };
    }

    return {
      ok: false,
      error: 'WhatsApp is not installed on this device.',
    };
  } catch (err: any) {
    return {
      ok: false,
      error: err?.message || 'Could not open WhatsApp chat.',
    };
  }
}

export interface StatementTransactionLine {
  date?: string;
  reference?: string;
  description?: string;
  amount: number;
  paid?: number;
  status?: string;
}

export interface StatementBuilderParams {
  partyType: 'customer' | 'supplier';
  partyName: string;
  partyPhone?: string;
  shopName?: string;
  shopPhone?: string;
  totalAmount: number;
  paidAmount: number;
  outstandingBalance: number;
  transactions?: StatementTransactionLine[];
  currencySymbol?: string;
}

const fmtAmt = (val: number, sym = '₹'): string =>
  `${sym}${Number(val || 0).toFixed(2)}`;

export function buildStatementMessage(params: StatementBuilderParams): string {
  const sym = params.currencySymbol || '₹';
  const lines: string[] = [];

  if (params.shopName?.trim()) {
    lines.push(`*${params.shopName.trim()}*`);
  }
  if (params.shopPhone?.trim()) {
    lines.push(`Contact: ${params.shopPhone.trim()}`);
  }
  if (lines.length > 0) {
    lines.push('--------------------------------');
  }

  const title =
    params.partyType === 'customer' ? 'CUSTOMER KHATA STATEMENT' : 'SUPPLIER ACCOUNT STATEMENT';
  lines.push(`*${title}*`);
  lines.push(
    `${params.partyType === 'customer' ? 'Customer' : 'Supplier'}: ${params.partyName || 'N/A'}`,
  );
  if (params.partyPhone?.trim()) {
    lines.push(`Phone: ${params.partyPhone.trim()}`);
  }
  lines.push(`Date: ${new Date().toLocaleDateString('en-IN')}`);
  lines.push('');

  const txns = (params.transactions || []).slice(0, 8);
  if (txns.length > 0) {
    lines.push('*Recent Transactions:*');
    txns.forEach((tx, idx) => {
      const refPart = tx.reference ? `${tx.reference}` : `#${idx + 1}`;
      const datePart = tx.date ? ` (${String(tx.date).slice(0, 10)})` : '';
      const descPart = tx.description ? ` - ${tx.description}` : '';
      const statusPart = tx.status ? ` [${tx.status}]` : '';
      lines.push(
        `${idx + 1}. ${refPart}${datePart}${descPart}: ${fmtAmt(tx.amount, sym)}${statusPart}`,
      );
    });
    if ((params.transactions || []).length > 8) {
      lines.push(`...and ${(params.transactions || []).length - 8} more entries`);
    }
    lines.push('');
  }

  lines.push('*Account Summary:*');
  lines.push(`Total Billed / Orders: ${fmtAmt(params.totalAmount, sym)}`);
  lines.push(`Total Paid: ${fmtAmt(params.paidAmount, sym)}`);
  lines.push(`*Outstanding Balance: ${fmtAmt(params.outstandingBalance, sym)}*`);
  lines.push('');
  if (params.outstandingBalance > 0) {
    lines.push('Kindly review and clear the pending balance at your convenience. Thank you!');
  } else {
    lines.push('Account is settled. Thank you for your business!');
  }

  return lines.join('\n');
}

export async function fetchInvoicePdfBase64(params: {
  invoiceId: string | number;
  isGrocery?: boolean;
}): Promise<{ base64: string; bytes?: Uint8Array }> {
  const endpoint = params.isGrocery
    ? `/grocery/billing/invoices/${params.invoiceId}/pdf`
    : `/billing/invoices/${params.invoiceId}/pdf`;

  const raw = await apiClient.get<ArrayBuffer>(endpoint, {
    responseType: 'arraybuffer',
    headers: { Accept: 'application/pdf' },
  });

  if (!raw) {
    throw new Error('Empty PDF response received from server.');
  }

  const bytes = raw instanceof Uint8Array ? raw : new Uint8Array(raw);
  if (bytes.length < 16) {
    throw new Error('Generated PDF is empty or invalid.');
  }

  const base64 = bytesToBase64(bytes);
  return { base64, bytes };
}

export async function downloadReportPdfFile(params: {
  endpoint?: string;
  queryParams?: Record<string, string>;
  fileName?: string;
}): Promise<{ ok: boolean; error?: string; method?: string }> {
  try {
    const endpoint = params.endpoint || '/reports/download-pdf';
    const raw = await apiClient.get<ArrayBuffer>(endpoint, {
      params: params.queryParams,
      responseType: 'arraybuffer',
      headers: { Accept: 'application/pdf' },
    });

    if (!raw) {
      throw new Error('Empty PDF response received from server.');
    }

    const bytes = raw instanceof Uint8Array ? raw : new Uint8Array(raw);
    if (bytes.length < 16) {
      throw new Error('Generated PDF report is empty or invalid.');
    }

    const fileName = params.fileName || `TulsiMart_Report_${new Date().toISOString().slice(0, 10)}.pdf`;

    if (Platform.OS === 'web') {
      const g: any = globalThis as any;
      const win = g?.window;
      const doc = g?.document;
      const BlobCtor = g?.Blob;
      if (win && doc && BlobCtor && win.URL?.createObjectURL) {
        const copy = new Uint8Array(bytes.byteLength);
        copy.set(bytes);
        const blob = new BlobCtor([copy.buffer], { type: 'application/pdf' });
        const url = win.URL.createObjectURL(blob);
        const a = doc.createElement('a');
        a.href = url;
        a.download = fileName;
        doc.body.appendChild(a);
        a.click();
        doc.body.removeChild(a);
        setTimeout(() => win.URL.revokeObjectURL(url), 1000);
        return { ok: true, method: 'web_download' };
      }
      return { ok: false, error: 'PDF download is not supported in this browser context.' };
    }

    if (Platform.OS === 'android' && PdfShareModule?.sharePdfBase64) {
      const base64 = bytesToBase64(bytes);
      await PdfShareModule.sharePdfBase64(base64, fileName, 'Tulsi Mart Sales Report PDF', false);
      return { ok: true, method: 'android_share_pdf' };
    }

    return { ok: false, error: 'PDF saving/sharing module is unavailable on this device.' };
  } catch (err: any) {
    return {
      ok: false,
      error: err?.response?.data?.detail || err?.message || 'Failed to download report PDF.',
    };
  }
}

export async function shareInvoicePdf(params: {
  invoiceId: string | number;
  invoiceNumber?: string;
  isGrocery?: boolean;
  message?: string;
  preferWhatsApp?: boolean;
}): Promise<{ ok: boolean; error?: string; code?: string; method?: string }> {
  try {
    const { base64, bytes } = await fetchInvoicePdfBase64({
      invoiceId: params.invoiceId,
      isGrocery: params.isGrocery,
    });

    const safeNumber = String(params.invoiceNumber || params.invoiceId || 'invoice').replace(
      /[^a-zA-Z0-9_-]/g,
      '_',
    );
    const fileName = `Invoice_${safeNumber}.pdf`;

    if (Platform.OS === 'web') {
      const g: any = globalThis as any;
      const win = g?.window;
      const doc = g?.document;
      const BlobCtor = g?.Blob;
      const FileCtor = g?.File;
      const nav = g?.navigator;

      if (win && BlobCtor && bytes) {
        const blobBytes = new Uint8Array(bytes.byteLength);
        blobBytes.set(bytes);
        const blob = new BlobCtor([blobBytes.buffer], { type: 'application/pdf' });
        if (nav?.share && FileCtor) {
          const file = new FileCtor([blob], fileName, { type: 'application/pdf' });
          if (!nav.canShare || nav.canShare({ files: [file] })) {
            await nav.share({
              files: [file],
              title: `Invoice ${params.invoiceNumber || ''}`.trim(),
              text: params.message || '',
            });
            return { ok: true, method: 'web_share' };
          }
        }

        if (doc && win.URL?.createObjectURL) {
          const url = win.URL.createObjectURL(blob);
          const a = doc.createElement('a');
          a.href = url;
          a.download = fileName;
          doc.body.appendChild(a);
          a.click();
          doc.body.removeChild(a);
          setTimeout(() => win.URL.revokeObjectURL(url), 1000);
          return { ok: true, method: 'web_download' };
        }
      }
      return { ok: false, error: 'PDF download is not available in this environment.' };
    }

    if (Platform.OS === 'android' && PdfShareModule?.sharePdfBase64) {
      await PdfShareModule.sharePdfBase64(
        base64,
        fileName,
        params.message || '',
        Boolean(params.preferWhatsApp),
      );
      return {
        ok: true,
        method: params.preferWhatsApp ? 'whatsapp_pdf' : 'android_share_pdf',
      };
    }

    return {
      ok: false,
      error: 'Native PDF sharing module is unavailable on this platform.',
    };
  } catch (err: any) {
    const code = err?.code || '';
    if (code === 'WHATSAPP_NOT_INSTALLED') {
      return {
        ok: false,
        code,
        error: 'WhatsApp is not installed on this device.',
      };
    }
    return {
      ok: false,
      code,
      error:
        err?.response?.data?.detail ||
        err?.message ||
        'Failed to generate or share the invoice PDF.',
    };
  }
}
