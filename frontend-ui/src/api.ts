export const API_BASE =
  typeof window !== 'undefined' && window.location.port === '5173'
    ? ''
    : 'http://127.0.0.1:8000';

export const INTERCEPT_ENDPOINT = 'http://127.0.0.1:8000/api/v1/intercept';
