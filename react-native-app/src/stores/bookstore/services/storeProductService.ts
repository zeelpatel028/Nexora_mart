import apiClient from '../../../api/apiClient';
import { BookstoreProductFormData } from '../utils/storeTypes';

export const bookstoreProductService = {
  async getProducts(params?: Record<string, any>) {
    const res = await apiClient.get('/v1/bookstore/product', { params });
    return (res as any)?.items || res || [];
  },

  async getProductById(id: string) {
    return apiClient.get(`/v1/bookstore/product/${id}`);
  },

  async createProduct(formData: BookstoreProductFormData) {
    const payload = {
      name: formData.basic.productName,
      sku: formData.basic.sku || undefined,
      barcode: formData.basic.barcode || undefined,
      category: formData.specifications.bookCategory,
      purchase_price_with_tax: parseFloat(formData.pricing.purchasePrice) || 0,
      selling_price_with_tax: parseFloat(formData.pricing.sellingPrice) || 0,
      selling_gst_rate: Number(formData.pricing.gstRate || 0),
      purchase_gst_rate: Number(formData.pricing.gstRate || 0),
      available_stock: parseFloat(formData.inventory.openingStock) || 0,
      low_stock_enabled: true,
      low_stock_qty: parseFloat(formData.inventory.minimumStock) || 5,
      attributes: {
        book_category: formData.specifications.bookCategory,
        author: formData.specifications.author,
        publisher: formData.specifications.publisher,
        isbn: formData.specifications.isbn,
        edition: formData.specifications.edition,
        binding: formData.specifications.binding,
        language: formData.specifications.language,
        publication_year: formData.specifications.publicationYear,
      },
    };
    return apiClient.post('/v1/bookstore/product', payload);
  },

  async updateProduct(id: string, formData: Partial<BookstoreProductFormData> | Record<string, any>) {
    return apiClient.put(`/v1/bookstore/product/${id}`, formData);
  },

  async deleteProduct(id: string) {
    return apiClient.delete(`/v1/bookstore/product/${id}`);
  },
};

export default bookstoreProductService;
