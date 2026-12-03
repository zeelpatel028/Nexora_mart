/**
 * Product Catalog, Dynamic Form Config & Variants Service
 */
import apiClient from '../../../api/apiClient';
import Endpoints, { getStoreEndpoints } from '../../../api/endpoints';
import {
  Product,
  ProductCreatePayload,
  ProductUpdatePayload,
  FormConfigResponse,
  Brand,
  ProductBatch,
  ProductVariant,
} from '../../../api/types';

const EP = getStoreEndpoints('furniture');

function normalizeStoreProduct(p: any): Product {
  if (!p) return p;
  const sellingPrice = Number(p.selling_price_with_tax ?? p.selling_price ?? 0);
  const purchasePrice = Number(p.purchase_price_with_tax ?? p.purchase_price ?? 0);
  const stock = Number(p.available_stock ?? p.inventory_record?.current_stock ?? p.current_stock ?? 0);
  const minStock = Number(p.low_stock_qty ?? p.inventory_record?.minimum_stock ?? p.min_stock_level ?? 5);
  const unit = p.selling_unit || p.unit || 'Piece';
  const gst = Number(p.selling_gst_rate ?? p.tax_rate ?? 0);
  return {
    ...p,
    name: p.name || p.product_name || 'Item',
    product_name: p.product_name || p.name || 'Item',
    selling_price: sellingPrice,
    selling_price_with_tax: sellingPrice,
    purchase_price: purchasePrice,
    purchase_price_with_tax: purchasePrice,
    tax_rate: gst,
    selling_gst_rate: gst,
    unit,
    selling_unit: unit,
    current_stock: stock,
    available_stock: stock,
    min_stock_level: minStock,
    low_stock_qty: minStock,
    inventory_record: p.inventory_record || {
      current_stock: stock,
      minimum_stock: minStock,
    },
  };
}

export const productService = {
  async getFormConfig(): Promise<FormConfigResponse> {
    try {
      return await apiClient.get<FormConfigResponse>(EP.PRODUCT.FORM_CONFIG);
    } catch {
      return apiClient.get<FormConfigResponse>(Endpoints.PRODUCTS.FORM_CONFIG);
    }
  },

  async getProducts(params?: {
    categoryId?: number;
    brandId?: number;
    search?: string;
    barcode?: string;
    statusFilter?: string;
    stockFilter?: string;
    isActive?: boolean;
    page?: number;
    limit?: number;
  }): Promise<Product[]> {
    const page = Math.max(1, params?.page || 1);
    const limit = Math.min(Math.max(1, params?.limit || 50), 200);

    const [storeRes, legacyRes] = await Promise.all([
      apiClient
        .get<any>(EP.PRODUCT.LIST, {
          params: {
            search: params?.search,
            low_stock_only: params?.stockFilter === 'low_stock' ? true : undefined,
            page,
            limit,
          },
        })
        .catch(() => null),
      apiClient
        .get<Product[]>(Endpoints.PRODUCTS.LIST, {
          params: {
            category_id: params?.categoryId,
            brand_id: params?.brandId,
            search: params?.search,
            barcode: params?.barcode,
            status_filter: params?.statusFilter,
            stock_filter: params?.stockFilter,
            is_active: params?.isActive !== undefined ? params.isActive : undefined,
            page,
            limit,
          },
        })
        .catch(() => [] as Product[]),
    ]);

    const storeItems: Product[] = Array.isArray(storeRes?.items)
      ? storeRes.items.map(normalizeStoreProduct)
      : Array.isArray(storeRes)
      ? storeRes.map(normalizeStoreProduct)
      : [];
    const legacyItems: Product[] = Array.isArray(legacyRes)
      ? legacyRes.map(normalizeStoreProduct)
      : [];

    const seen = new Set<string>();
    const combined: Product[] = [];
    for (const item of [...storeItems, ...legacyItems]) {
      const key = String(item.id);
      if (!seen.has(key)) {
        seen.add(key);
        combined.push(item);
      }
    }
    return combined;
  },

  /**
   * Fetches all products using controlled batch pagination.
   * Safe alternative to requesting unsupported limits.
   */
  async getAllProducts(params?: {
    categoryId?: number;
    brandId?: number;
    search?: string;
    barcode?: string;
    statusFilter?: string;
    stockFilter?: string;
    isActive?: boolean;
    batchSize?: number;
  }): Promise<Product[]> {
    const batchSize = Math.min(Math.max(1, params?.batchSize || 100), 200);
    let currentPage = 1;
    const allProducts: Product[] = [];
    let hasMore = true;

    while (hasMore) {
      const batch = await productService.getProducts({
        ...params,
        page: currentPage,
        limit: batchSize,
      });

      if (!batch || !Array.isArray(batch) || batch.length === 0) {
        hasMore = false;
      } else {
        allProducts.push(...batch);
        if (batch.length < batchSize) {
          hasMore = false;
        } else {
          currentPage += 1;
        }
      }

      if (currentPage > 50) break;
    }

    return allProducts;
  },

  async getProduct(id: string | number): Promise<Product> {
    const idStr = String(id);
    if (/^\d+$/.test(idStr)) {
      try {
        const res = await apiClient.get<Product>(Endpoints.PRODUCTS.DETAIL(id));
        return normalizeStoreProduct(res);
      } catch {
        // Fallback to store-specific endpoint
      }
    }
    const res = await apiClient.get<Product>(EP.PRODUCT.DETAIL(id));
    return normalizeStoreProduct(res);
  },

  async createProduct(payload: ProductCreatePayload): Promise<Product> {
    return apiClient.post<Product>(Endpoints.PRODUCTS.CREATE, payload);
  },

  async updateProduct(id: string | number, payload: ProductUpdatePayload): Promise<Product> {
    const idStr = String(id);
    if (/^\d+$/.test(idStr)) {
      return apiClient.put<Product>(Endpoints.PRODUCTS.UPDATE(id), payload);
    }
    return apiClient.put<Product>(EP.PRODUCT.UPDATE(id), payload);
  },

  async deleteProduct(id: string | number): Promise<{ message: string }> {
    const idStr = String(id);
    if (/^\d+$/.test(idStr)) {
      return apiClient.delete(Endpoints.PRODUCTS.DELETE(id));
    }
    return apiClient.delete(EP.PRODUCT.DELETE(id));
  },

  async getBrands(): Promise<Brand[]> {
    return apiClient.get<Brand[]>(Endpoints.BRANDS.LIST);
  },

  async createBrand(payload: { name: string; code?: string; is_active?: boolean }): Promise<Brand> {
    return apiClient.post<Brand>(Endpoints.BRANDS.CREATE, payload);
  },

  async getProductBatches(productId: string | number): Promise<ProductBatch[]> {
    return apiClient.get<ProductBatch[]>(Endpoints.PRODUCTS.BATCHES(productId));
  },

  async addProductBatch(productId: string | number, payload: any): Promise<ProductBatch> {
    return apiClient.post<ProductBatch>(Endpoints.PRODUCTS.BATCHES(productId), payload);
  },

  async getProductVariants(productId: string | number): Promise<ProductVariant[]> {
    return apiClient.get<ProductVariant[]>(Endpoints.PRODUCTS.VARIANTS(productId));
  },

  async addProductVariant(productId: string | number, payload: any): Promise<ProductVariant> {
    return apiClient.post<ProductVariant>(Endpoints.PRODUCTS.VARIANTS(productId), payload);
  },
};

export default productService;
