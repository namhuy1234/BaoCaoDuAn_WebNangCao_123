import type { Metadata } from "next";
import { CategoriesAdmin } from "@/components/dashboard/CategoriesAdmin";
import { RequireAdmin } from "@/components/dashboard/shared";
import { PageHeader } from "@/components/layout/PageHeader";

// Nội dung phụ thuộc trạng thái đăng nhập ở trình duyệt nên không dựng sẵn App Shell.
export const instant = false;

export const metadata: Metadata = { title: "Quản lý danh mục" };

export default function CategoriesAdminPage() {
  return (
    <>
      <PageHeader title="Danh mục" description="Thêm, sửa, xóa danh mục món ăn. Thay đổi hiện ngay ở trang công khai." />
      <RequireAdmin>
        <CategoriesAdmin />
      </RequireAdmin>
    </>
  );
}
