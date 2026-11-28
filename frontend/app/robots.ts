import type { MetadataRoute } from "next";

const SITE = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

/** /robots.txt (NFR-SEO-003): cho phép trang công khai, chặn trang quản lý và đăng nhập. */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/dashboard", "/login", "/register", "/forgot-password", "/reset-password"] },
    sitemap: `${SITE}/sitemap.xml`,
  };
}
