import {
  BaseProductBasicInfo,
  BaseProductPricingInfo,
  BaseProductInventoryInfo,
  BaseProductUnitInfo,
  ProductVariantItem,
} from './commonTypes';

export interface BookstoreSpecifications {
  bookCategory: string;
  author: string;
  publisher: string;
  isbn?: string;
  edition?: string;
  binding?: string;
  language?: string;
  publicationYear?: string;
}

export interface BookstoreProductFormData {
  basic: BaseProductBasicInfo;
  pricing: BaseProductPricingInfo;
  inventory: BaseProductInventoryInfo;
  units: BaseProductUnitInfo;
  specifications: BookstoreSpecifications;
  variants?: ProductVariantItem[];
}
