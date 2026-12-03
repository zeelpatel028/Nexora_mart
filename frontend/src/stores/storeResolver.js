/**
 * Store Module Resolver for React Frontend.
 * Strictly maps the authenticated user's store type to its corresponding store package.
 * Prevents unauthorized cross-store module switching from routes or client parameters.
 */
import { resolveCanonicalStoreType } from '../constants/storeTypes';
import groceryStore from './grocery';
import clothingStore from './clothing';
import agroStore from './agro';
import plasticStore from './plastic';
import handloomStore from './handloom';
import furnitureStore from './furniture';
import bookstoreStore from './bookstore';
import medicalStore from './medical';

const STORE_REGISTRY = {
  grocery: groceryStore,
  clothing: clothingStore,
  agro: agroStore,
  plastic: plasticStore,
  handloom: handloomStore,
  furniture: furnitureStore,
  bookstore: bookstoreStore,
  medical: medicalStore,
};

export function getStoreModule(rawStoreType) {
  const canonical = resolveCanonicalStoreType(rawStoreType);
  return STORE_REGISTRY[canonical] || STORE_REGISTRY.grocery;
}

export default {
  resolveCanonicalStoreType,
  getStoreModule,
};
