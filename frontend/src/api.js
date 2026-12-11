import { accessToken } from './auth';

const base = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

export function mediaUrl(url) {
  return url?.startsWith('/') ? `${base}${url}` : url;
}

export async function api(path, options = {}) {
  const token = await accessToken();
  const response = await fetch(`${base}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === 'string' ? body.detail : `Request failed (${response.status}). Please try again.`);
  }
  return response.status === 204 ? null : response.json();
}

export async function uploadPhoto(file, title, onProgress) {
  const result = await api('/api/photos', {
    method: 'POST', body: JSON.stringify({ title, content_type: file.type, size: file.size }),
  });
  try {
    await new Promise((resolve, reject) => {
      const request = new XMLHttpRequest();
      const local = result.upload_url.startsWith('/');
      request.open('PUT', local ? `${base}${result.upload_url}` : result.upload_url);
      request.setRequestHeader('Content-Type', file.type);
      if (!local) request.setRequestHeader('x-goog-if-generation-match', '0');
      request.timeout = 120000;
      request.upload.onprogress = (event) => {
        if (event.lengthComputable) onProgress(Math.round(event.loaded / event.total * 100));
      };
      request.onload = () => request.status >= 200 && request.status < 300
        ? resolve() : reject(new Error('Upload failed. Please try again.'));
      request.onerror = () => reject(new Error('Upload could not connect. Check your connection or bucket CORS settings.'));
      request.ontimeout = () => reject(new Error('Upload timed out. Please try again.'));
      request.send(file);
    });
  } catch (error) {
    // Clean up a failed reservation; keep the original upload error visible.
    await api(`/api/photos/${result.photo.id}`, { method: 'DELETE' }).catch(() => {});
    throw error;
  }
  return result.photo;
}
