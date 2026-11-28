// Unit test phần bổ sung cho báo cáo cuối kỳ: JSON-LD công thức (NFR-SEO-001), form danh mục (FR-CAT-003/004).
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { EMPTY_CATEGORY, validateCategory } from "../lib/category-form.ts";
import { recipeJsonLd, toJsonLdScript } from "../lib/recipe-jsonld.ts";
import type { RecipeDetailDto } from "../types/index.ts";

const recipe = {
  id: "r1", title: "Phở bò tái lăn", slug: "pho-bo-tai-lan", description: "Phở Hà Nội", instructions: "",
  prepTime: 30, cookTime: 90, servings: 4, difficulty: "Medium", status: "Published", publishedAt: "2026-11-01T00:00:00Z",
  categoryId: "c1", categoryName: "Phở và bún", categorySlug: "pho-va-bun", authorId: "a1", authorName: "Tác giả",
  rowVersion: "AA==", nutrition: { calories: 450, protein: null, carbohydrates: null, fat: null, fiber: null, sodium: null },
  ingredients: [
    { id: "i2", name: "Hành lá", quantity: 2, unit: "nhánh", notes: null, orderIndex: 2 },
    { id: "i1", name: "Thịt bò", quantity: 300, unit: "gram", notes: null, orderIndex: 1 },
  ],
  steps: [
    { id: "s2", title: "Chan nước", description: "Chan nước dùng", timerMinutes: null, imageUrl: null, stepNumber: 2 },
    { id: "s1", title: "Ninh xương", description: "Ninh xương 3 giờ", timerMinutes: 180, imageUrl: null, stepNumber: 1 },
  ],
  images: [
    { id: "g2", originalUrl: "/uploads/recipes/r1/b.jpg", altText: null, isPrimary: false, orderIndex: 1 },
    { id: "g1", originalUrl: "/uploads/recipes/r1/a.jpg", altText: null, isPrimary: true, orderIndex: 0 },
  ],
} as unknown as RecipeDetailDto;

describe("recipeJsonLd (Schema.org Recipe)", () => {
  const data = recipeJsonLd(recipe);
  it("đúng kiểu và tên món", () => {
    assert.equal(data["@type"], "Recipe");
    assert.equal(data.name, "Phở bò tái lăn");
  });
  it("thời gian theo ISO 8601", () => {
    assert.equal(data.prepTime, "PT30M");
    assert.equal(data.cookTime, "PT90M");
    assert.equal(data.totalTime, "PT120M");
  });
  it("ảnh chính đứng đầu, có địa chỉ đầy đủ", () => {
    assert.equal(data.image.length, 2);
    assert.match(data.image[0], /^http:\/\/localhost:5000\/uploads\/recipes\/r1\/a\.jpg$/);
  });
  it("nguyên liệu và bước theo đúng thứ tự", () => {
    assert.deepEqual(data.recipeIngredient, ["300 gram Thịt bò", "2 nhánh Hành lá"]);
    assert.equal(data.recipeInstructions[0].name, "Ninh xương");
  });
  it("có calo khi có dinh dưỡng", () => {
    assert.equal(data.nutrition?.calories, "450 calories");
  });
});

describe("toJsonLdScript", () => {
  it("không thể đóng thẻ script bằng dữ liệu người dùng (chống XSS)", () => {
    const html = toJsonLdScript({ name: "</script><script>alert(1)</script>" });
    assert.ok(!html.includes("<"));
    assert.equal(JSON.parse(html).name, "</script><script>alert(1)</script>");
  });
});

describe("validateCategory", () => {
  it("tên hợp lệ", () => assert.equal(validateCategory({ ...EMPTY_CATEGORY, name: "Món miền Trung" }), null));
  it("tên quá ngắn hoặc quá dài", () => {
    assert.match(validateCategory({ ...EMPTY_CATEGORY, name: " a " }) ?? "", /2 đến 50/);
    assert.match(validateCategory({ ...EMPTY_CATEGORY, name: "x".repeat(51) }) ?? "", /2 đến 50/);
  });
  it("chặn HTML trong tên", () => assert.match(validateCategory({ ...EMPTY_CATEGORY, name: "<b>Món</b>" }) ?? "", /HTML/));
  it("ảnh chỉ nhận http(s) hoặc /uploads/", () => {
    assert.equal(validateCategory({ ...EMPTY_CATEGORY, name: "Món", imageUrl: "/uploads/categories/a.jpg" }), null);
    assert.match(validateCategory({ ...EMPTY_CATEGORY, name: "Món", imageUrl: "javascript:alert(1)" }) ?? "", /http/);
  });
});
