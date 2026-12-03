import { enhanceApiError } from './interceptors';

export function unwrapApiResponse<T = any>(res: any): T {
  if (res && typeof res === 'object' && 'data' in res && res.data !== undefined && !('items' in res)) {
    return res.data as T;
  }
  return res as T;
}

export function handleMobileApiError(error: any): Error {
  if (error instanceof Error && (error as any).status !== undefined) {
    return error;
  }
  return enhanceApiError(error);
}
