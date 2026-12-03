import { BookstoreProductFormData } from './storeTypes';

export function validateBookstoreProduct(data: BookstoreProductFormData): {
  isValid: boolean;
  errors: Record<string, string>;
} {
  const errors: Record<string, string> = {};
  if (!data.specifications.author || !data.specifications.author.trim()) {
    errors.author = 'Author / Brand is required.';
  }
  if (!data.specifications.publisher || !data.specifications.publisher.trim()) {
    errors.publisher = 'Publisher is required.';
  }
  return {
    isValid: Object.keys(errors).length === 0,
    errors,
  };
}
