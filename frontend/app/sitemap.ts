import type { MetadataRoute } from "next";
import { connection } from "next/server";
import { apiGet } from "@/lib/api/server";
import type { CategoryDto, PagedResult, RecipeSummaryDto } from "@/types";

const SITE = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

/**
 * /sitemap.xml (NFR-SEO-003): trang chính, mọi danh mục và mọi công thức đã đăng.
 * Dựng lúc có request (không gọi API khi build); API lỗi thì vẫn trả các trang cố định.
 */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  await connection();
  const fixed: MetadataRoute.Sitemap = ["", "/recipes", "/categories", "/recipes/search"].map((path) => ({
    url: `${SITE}${path}`,
    changeFrequency: "daily",
    priority: path ? 0.8 : 1,
  }));

  try {
    const categories = (await apiGet<CategoryDto[]>("/categories")) ?? [];
    const recipes: RecipeSummaryDto[] = [];
    // Khách chỉ thấy bài đã đăng; mỗi trang tối đa 50 bài theo giới hạn của API.
    for (let page = 1; page <= 40; page++) {
      const result = await apiGet<PagedResult<RecipeSummaryDto>>("/recipes", { page, pageSize: 50 });
      if (!result) break;
      recipes.push(...result.items);
      if (!result.hasNextPage) break;
    }
    return [
      ...fixed,
      ...categories.map((c) => ({ url: `${SITE}/categories/${c.slug}`, changeFrequency: "weekly" as const, priority: 0.6 })),
      ...recipes.map((r) => ({ url: `${SITE}/recipes/${r.slug}`, lastModified: r.createdAt, changeFrequency: "weekly" as const, priority: 0.7 })),
    ];
  } catch {
    return fixed;
  }
}
