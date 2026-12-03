/**
 * Standardized API Error & Response Handlers for 401, 403, 404, 422, 429, 500.
 */
export function normalizeApiError(error) {
  if (!error) {
    const err = new Error('An unexpected error occurred.');
    err.status = 500;
    err.statusCode = 500;
    return err;
  }

  if (!error.response) {
    const status = error.status || 0;
    const err = new Error(error.message || 'Unable to reach Tulsi Mart backend server.');
    err.status = status;
    err.statusCode = status;
    return err;
  }

  const { status, data, headers } = error.response;
  let message = '';
  if (data) {
    if (typeof data.detail === 'string') {
      message = data.detail;
    } else if (Array.isArray(data.detail) && data.detail.length > 0) {
      message = data.detail.map((d) => d.msg || d.message || JSON.stringify(d)).join('; ');
    } else if (typeof data.message === 'string') {
      message = data.message;
    }
  }

  if (!message || message === 'Request failed' || message.includes('Internal Server Error')) {
    if (status === 400) message = 'Validation error. Please check your inputs.';
    else if (status === 401) message = 'Authentication required. Please log in.';
    else if (status === 403) message = 'Access denied. You do not have permission for this store resource.';
    else if (status === 404) message = 'The requested resource was not found.';
    else if (status === 409) message = 'Duplicate record already exists.';
    else if (status === 422) message = 'Validation error. Please verify the submitted fields.';
    else if (status === 429) message = 'Too many requests. Please wait before retrying.';
    else if (status >= 500) message = 'Server error occurred. Please try again shortly.';
    else message = 'Request failed.';
  }

  const retryHeader = headers?.['retry-after'] || headers?.['Retry-After'];
  const retryAfter =
    typeof data?.retryAfter === 'number'
      ? data.retryAfter
      : retryHeader
      ? parseInt(String(retryHeader), 10)
      : status === 429
      ? 300
      : null;

  const enhanced = new Error(message);
  enhanced.status = status;
  enhanced.statusCode = status;
  enhanced.data = data;
  enhanced.retryAfter = Number.isNaN(retryAfter) ? null : retryAfter;
  return enhanced;
}

export function unwrapData(res) {
  if (res && typeof res === 'object' && 'data' in res && res.data !== undefined && !('items' in res)) {
    return res.data;
  }
  return res;
}
