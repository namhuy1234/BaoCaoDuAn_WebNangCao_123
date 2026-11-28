using CulinaryBlog.Domain.Common;
using CulinaryBlog.Infrastructure.Persistence.Seed;

namespace CulinaryBlog.UnitTests;

/// <summary>Dữ liệu mẫu không được để trống ảnh: mỗi món có đúng một ảnh và ảnh nào cũng ghi nguồn, giấy phép.</summary>
public class SeedImageTests
{
    private static readonly string Folder = Path.Combine(AppContext.BaseDirectory, "SeedImages");

    private static IEnumerable<string> Dishes => SeedData.Categories.SelectMany(c => c.Dishes);

    [Fact]
    public void Moi_mon_mau_deu_co_anh()
    {
        var missing = Dishes.Where(d => !File.Exists(Path.Combine(Folder, SlugHelper.Generate(d) + ".jpg"))).ToList();
        Assert.True(missing.Count == 0, "Thiếu ảnh: " + string.Join(", ", missing));
        Assert.Equal(120, Dishes.Count());
    }

    [Fact]
    public void Anh_la_file_JPEG_that_va_khong_qua_lon()
    {
        foreach (var file in Directory.GetFiles(Folder, "*.jpg"))
        {
            var bytes = File.ReadAllBytes(file);
            Assert.True(bytes is [0xFF, 0xD8, 0xFF, ..], $"{Path.GetFileName(file)} không phải JPEG");
            Assert.InRange(bytes.Length, 5_000, 1_000_000);
        }
    }

    [Fact]
    public void Anh_nao_cung_ghi_nguon_va_giay_phep()
    {
        var credits = File.ReadAllText(Path.Combine(Folder, "NGUON_ANH.md"));
        foreach (var file in Directory.GetFiles(Folder, "*.jpg"))
            Assert.Contains(Path.GetFileName(file), credits);
        Assert.Contains("Wikimedia Commons", credits);
    }
}
