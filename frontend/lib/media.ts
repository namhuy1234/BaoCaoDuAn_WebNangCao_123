const API_ORIGIN = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:5000";

/** Ảnh trên MinIO là địa chỉ đầy đủ (http://...), dùng nguyên; ảnh lưu đĩa dạng "/uploads/..." thì ghép địa chỉ API. */
export function mediaUrl(url: string | null | undefined) {
  if (!url) return null;
  if (/^https?:\/\//i.test(url)) return url;
  return url.startsWith("/") ? `${API_ORIGIN}${url}` : null;
}
