import Link from "next/link";
import { connection } from "next/server";
import { CookingPot, LayoutGrid } from "lucide-react";
import { ErrorState } from "@/components/common/ErrorState";
import { EmptyState } from "@/components/common/EmptyState";
import { Skeleton } from "@/components/ui/skeleton";
import { getCategories } from "@/lib/api/categories";
import { getErrorMessage } from "@/lib/api/errors";
import { mediaUrl } from "@/lib/media";
import type { CategoryDto } from "@/types";

/** Server Component: chạy lúc có request, dữ liệu lấy qua cache. */
export async function CategoryList({ limit }: { limit?: number }) {
  await connection();

  let categories: CategoryDto[];
  try {
    categories = await getCategories();
  } catch (error) {
    return <ErrorState title="Không tải được danh mục" message={`${getErrorMessage(error)} Hãy chạy backend ở cổng 5000.`} />;
  }

  if (categories.length === 0) {
    return <EmptyState icon={LayoutGrid} title="Chưa có danh mục" description="Quản trị viên chưa tạo danh mục nào." />;
  }

  return (
    <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
      {categories.slice(0, limit).map((category) => (
        <li key={category.id}>
          <Link
            href={`/categories/${category.slug}`}
            className="group flex h-full flex-col overflow-hidden rounded-xl border bg-card transition-colors hover:border-primary/50 hover:bg-accent"
          >
            <CategoryCover category={category} />
            <span className="flex flex-col gap-1 p-3">
              <span className="font-semibold group-hover:text-primary">{category.name}</span>
              <span className="text-sm text-muted-foreground">{category.recipeCount} công thức</span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

/** Ảnh đại diện của danh mục; chưa có ảnh thì hiện nền chuyển màu. */
function CategoryCover({ category }: { category: CategoryDto }) {
  const src = mediaUrl(category.imageUrl);
  if (src) {
    // eslint-disable-next-line @next/next/no-img-element -- ảnh do backend phục vụ, kích thước đã thu nhỏ sẵn
    return <img src={src} alt={category.name} loading="lazy" className="aspect-[4/3] w-full object-cover transition-transform duration-300 group-hover:scale-105" />;
  }
  return (
    <span className="flex aspect-[4/3] w-full items-center justify-center bg-gradient-to-br from-orange-100 via-amber-50 to-rose-100 dark:from-orange-950/60 dark:via-stone-900 dark:to-rose-950/50">
      <CookingPot className="size-10 text-primary/60" aria-hidden />
    </span>
  );
}

export function CategoryListSkeleton({ count = 8 }: { count?: number }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4" role="status" aria-label="Đang tải danh mục">
      {Array.from({ length: count }, (_, i) => (
        <Skeleton key={i} className="aspect-[4/5] rounded-xl" />
      ))}
    </div>
  );
}
