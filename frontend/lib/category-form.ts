/** Form danh mục của trang quản trị: hàm thuần để kiểm thử bằng node:test. */
export interface CategoryDraft {
  name: string;
  description: string;
  imageUrl: string;
}

export const EMPTY_CATEGORY: CategoryDraft = { name: "", description: "", imageUrl: "" };

/** Kiểm tra giống FluentValidation ở backend để báo lỗi ngay, backend vẫn kiểm tra lại. */
export function validateCategory(draft: CategoryDraft): string | null {
  const name = draft.name.trim();
  if (name.length < 2 || name.length > 50) return "Tên danh mục dài từ 2 đến 50 ký tự.";
  if (/[<>]/.test(name)) return "Tên danh mục không được chứa HTML.";
  if (draft.description.length > 2000) return "Mô tả tối đa 2000 ký tự.";
  const image = draft.imageUrl.trim();
  if (image && !/^(https?:\/\/|\/uploads\/)/i.test(image)) return "Ảnh phải là địa chỉ http(s) hoặc đường dẫn /uploads/...";
  return null;
}
