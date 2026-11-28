using CulinaryBlog.Application.Categories;

namespace CulinaryBlog.UnitTests;

/// <summary>Ảnh danh mục: máy chủ kiểm tra cùng luật với form frontend (category-form.ts).</summary>
public class CategoryImageUrlTests
{
    private static bool IsValid(string? imageUrl) =>
        new UpdateCategoryValidator().Validate(new UpdateCategoryCommand(Guid.NewGuid(), "Phở và bún", null, imageUrl, 0)).IsValid;

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("https://example.com/pho.jpg")]
    [InlineData("http://localhost:9000/culinary/categories/pho.jpg")]
    [InlineData("/uploads/categories/pho.jpg")]
    public void Chap_nhan_dia_chi_http_https_hoac_anh_da_tai_len(string? url) => Assert.True(IsValid(url));

    [Theory]
    [InlineData("javascript:alert(1)")]
    [InlineData("data:image/svg+xml;base64,PHN2Zz4=")]
    [InlineData("ftp://example.com/a.jpg")]
    [InlineData("anh.jpg")]
    public void Tu_choi_dia_chi_nguy_hiem_hoac_sai_dinh_dang(string url) => Assert.False(IsValid(url));
}
