import { mediaUrl } from "./media.ts";
import type { RecipeDetailDto } from "@/types";

/** Thời lượng ISO 8601 cho Schema.org, ví dụ 90 phút -> "PT90M". */
const minutes = (value: number) => `PT${Math.max(0, Math.round(value))}M`;

/**
 * Dữ liệu có cấu trúc Schema.org/Recipe (NFR-SEO-001) để công cụ tìm kiếm hiện kết quả dạng công thức
 * (ảnh, thời gian nấu, nguyên liệu). Thuần dữ liệu nên kiểm thử được bằng node:test.
 */
export function recipeJsonLd(recipe: RecipeDetailDto) {
  const images = [...recipe.images]
    .sort((a, b) => Number(b.isPrimary) - Number(a.isPrimary))
    .map((image) => mediaUrl(image.originalUrl))
    .filter((url): url is string => !!url);
  const n = recipe.nutrition;

  return {
    "@context": "https://schema.org",
    "@type": "Recipe",
    name: recipe.title,
    description: recipe.description,
    image: images,
    author: { "@type": "Person", name: recipe.authorName },
    datePublished: recipe.publishedAt ?? undefined,
    recipeCategory: recipe.categoryName,
    recipeCuisine: "Vietnamese",
    prepTime: minutes(recipe.prepTime),
    cookTime: minutes(recipe.cookTime),
    totalTime: minutes(recipe.prepTime + recipe.cookTime),
    recipeYield: `${recipe.servings} người`,
    recipeIngredient: [...recipe.ingredients]
      .sort((a, b) => (a.orderIndex ?? 0) - (b.orderIndex ?? 0))
      .map((i) => [i.quantity, i.unit, i.name].filter((part) => part !== null && part !== undefined && part !== "").join(" ")),
    recipeInstructions: [...recipe.steps]
      .sort((a, b) => (a.stepNumber ?? 0) - (b.stepNumber ?? 0))
      .map((step) => ({ "@type": "HowToStep", name: step.title, text: step.description })),
    nutrition: n?.calories ? { "@type": "NutritionInformation", calories: `${n.calories} calories` } : undefined,
  };
}

/** Chuỗi JSON an toàn để nhúng vào thẻ <script>: thoát "<" để nội dung không thể đóng thẻ script (chống XSS). */
export function toJsonLdScript(data: unknown) {
  return JSON.stringify(data).replace(/</g, "\\u003c");
}
