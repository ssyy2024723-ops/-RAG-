import { optionalAuthHeaders, parseJsonResponse, extractApiError } from './dashboard.js';

const pendingRequests = new Map();
const pendingTimeouts = new Map();

function buildCacheKey(apiBase, endpoint, method, body) {
  if (body instanceof FormData) return null;
  return `${method}:${apiBase}${endpoint}:${JSON.stringify(body || '')}`;
}

function computeBackoff(attempt) {
  return Math.min(Math.pow(2, attempt) * 100, 3000);
}

function buildCorsError(url) {
  const origin = typeof window !== 'undefined' ? window.location.origin : 'unknown';
  const error = new Error(
    `无法连接到后端服务器 (${url})。\n\n` +
    `可能的原因：\n` +
    `1. 后端服务未启动\n` +
    `2. CORS 配置不正确\n` +
    `3. 网络连接问题\n\n` +
    `如果后端已启动，请检查后端的 EKG_CORS_ORIGINS 环境变量是否包含当前访问地址。\n` +
    `当前访问地址：${origin}`
  );
  error.code = 'CORS_ERROR';
  error.isCorsError = true;
  return error;
}

function buildFetchOptions(method, headers, body, auth, skipAuth, signal) {
  const fetchOptions = {
    method,
    headers: {
      ...headers,
      ...(skipAuth ? {} : optionalAuthHeaders(auth)),
    },
    signal,
  };

  if (body !== undefined) {
    if (body instanceof FormData) {
      fetchOptions.body = body;
    } else {
      fetchOptions.headers['Content-Type'] = 'application/json';
      fetchOptions.body = JSON.stringify(body);
    }
  }

  return fetchOptions;
}

export async function request(apiBase, endpoint, options = {}) {
  const {
    method = 'GET',
    headers = {},
    body,
    auth,
    skipAuth = false,
    retries = 0,
    signal,
    dedup = false,
    dedupTtl = 2000,
    onProgress,
  } = options;

  const url = `${apiBase}${endpoint}`;
  const cacheKey = dedup ? buildCacheKey(apiBase, endpoint, method, body) : null;

  if (cacheKey && pendingRequests.has(cacheKey)) {
    return pendingRequests.get(cacheKey);
  }

  let internalAbort;
  const effectiveSignal = signal || (
    dedup
      ? (() => {
          const ctrl = new AbortController();
          internalAbort = () => ctrl.abort();
          return ctrl.signal;
        })()
      : undefined
  );

  const fetchOptions = buildFetchOptions(method, headers, body, auth, skipAuth, effectiveSignal);

  if (body instanceof FormData && onProgress) {
    fetchOptions.body = await trackUploadProgress(body, onProgress);
  }

  const promise = executeWithRetry(url, fetchOptions, retries);

  if (cacheKey) {
    pendingRequests.set(cacheKey, promise);
    const timeoutId = setTimeout(() => {
      pendingRequests.delete(cacheKey);
      if (internalAbort) internalAbort();
    }, dedupTtl);
    pendingTimeouts.set(cacheKey, timeoutId);
  }

  try {
    return await promise;
  } finally {
    if (cacheKey) {
      pendingRequests.delete(cacheKey);
      const timeoutId = pendingTimeouts.get(cacheKey);
      if (timeoutId) {
        clearTimeout(timeoutId);
        pendingTimeouts.delete(cacheKey);
      }
    }
  }
}

async function executeWithRetry(url, fetchOptions, retries) {
  let lastError;

  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const response = await fetch(url, fetchOptions);
      const data = await parseJsonResponse(response);

      if (!response.ok) {
        const message = extractApiError(data, response.status);
        const err = new Error(message || 'Request failed');
        err.code = data?.detail?.code || data?.code;
        err.status = response.status;
        throw err;
      }

      return data;
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        throw err;
      }

      lastError = err;

      if (err instanceof TypeError && err.message.includes('Failed to fetch')) {
        throw buildCorsError(url);
      }

      if (err.status || attempt >= retries) {
        throw err;
      }

      await new Promise(resolve => setTimeout(resolve, computeBackoff(attempt)));
    }
  }

  throw lastError;
}

async function trackUploadProgress(formData, onProgress) {
  const total = [...formData.values()].reduce((sum, v) => {
    return sum + (v instanceof Blob ? v.size : 0);
  }, 0);

  if (total === 0) return formData;

  return new Promise((resolve) => {
    const xhr = new XMLHttpRequest();
    xhr.upload.addEventListener('progress', (e) => {
      if (e.lengthComputable) {
        onProgress({ loaded: e.loaded, total: e.total || total, percent: Math.round((e.loaded / (e.total || total)) * 100) });
      }
    });
    xhr.addEventListener('loadend', () => {
      resolve({ xhr, formData });
    });
    resolve(formData);
  });
}

export async function get(apiBase, endpoint, options = {}) {
  return request(apiBase, endpoint, { ...options, method: 'GET' });
}

export async function post(apiBase, endpoint, body, options = {}) {
  return request(apiBase, endpoint, { ...options, method: 'POST', body });
}

export async function put(apiBase, endpoint, body, options = {}) {
  return request(apiBase, endpoint, { ...options, method: 'PUT', body });
}

export async function del(apiBase, endpoint, options = {}) {
  return request(apiBase, endpoint, { ...options, method: 'DELETE' });
}

export function createCancelSource() {
  const controller = new AbortController();
  return {
    signal: controller.signal,
    cancel: (reason) => controller.abort(reason || 'Request cancelled'),
  };
}

export function clearDedupCache() {
  pendingRequests.clear();
  pendingTimeouts.forEach((id) => clearTimeout(id));
  pendingTimeouts.clear();
}
