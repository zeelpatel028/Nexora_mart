/**
 * Form Validation Utilities
 */
export const isValidEmail = (email: string): boolean => {
  const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return re.test(email.trim());
};

export const normalizeIndianPhone = (phone: string): string => {
  const digits = phone.replace(/\D/g, '');
  if (digits.length === 12 && digits.startsWith('91')) {
    return digits.slice(2);
  }
  return digits;
};

export const isValidPhone = (phone: string): boolean => {
  const digits = normalizeIndianPhone(phone.trim());
  return /^[6-9]\d{9}$/.test(digits);
};

export const validatePassword = (password: string): { isValid: boolean; message?: string } => {
  if (!password || password.length < 8) {
    return { isValid: false, message: 'Password must be at least 8 characters long' };
  }
  if (!/[A-Z]/.test(password)) {
    return { isValid: false, message: 'Must contain at least one uppercase letter (A-Z)' };
  }
  if (!/[a-z]/.test(password)) {
    return { isValid: false, message: 'Must contain at least one lowercase letter (a-z)' };
  }
  if (!/[0-9]/.test(password)) {
    return { isValid: false, message: 'Must contain at least one number (0-9)' };
  }
  if (!/[@$!%*?&#^()_+\-=\[\]{}|;:,.<>~`'"\\/]/.test(password)) {
    return { isValid: false, message: 'Must contain at least one special character (e.g. @#$!)' };
  }
  return { isValid: true };
};

