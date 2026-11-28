using CulinaryBlog.Application.Common;
using CulinaryBlog.Infrastructure.Caching;
using CulinaryBlog.Infrastructure.Jobs;
using CulinaryBlog.Infrastructure.Storage;
using Microsoft.Extensions.Caching.Distributed;
using Microsoft.Extensions.Caching.Memory;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using SkiaSharp;

namespace CulinaryBlog.UnitTests;

/// <summary>Phần bổ sung cuối kỳ: thu nhỏ ảnh (FR-JOB-002), kho file (FR-FILE), cache (NFR-PERF-003).</summary>
public class CuoiKyTests
{
    [Theory]
    [InlineData(1200, 900, 800, 600)]   // ảnh 4:3 lớn: thu về vừa khung
    [InlineData(2000, 500, 800, 200)]   // ảnh rất ngang: chạm cạnh rộng trước
    [InlineData(400, 300, 400, 300)]    // ảnh nhỏ hơn khung: giữ nguyên, không phóng to
    public void Anh_vua_giu_ti_le_va_nam_trong_khung(int w, int h, int ew, int eh)
    {
        using var source = new SKBitmap(w, h);
        using var medium = RecipeImageResizeJob.FitInside(source, 800, 600);
        Assert.Equal((ew, eh), (medium.Width, medium.Height));
    }

    [Fact]
    public void Anh_thu_nho_luon_vuong_300x300()
    {
        using var source = new SKBitmap(1200, 700);
        using var thumb = RecipeImageResizeJob.CropSquare(source, 300);
        Assert.Equal((300, 300), (thumb.Width, thumb.Height));
    }

    [Fact]
    public async Task Kho_file_tren_dia_chan_duong_dan_thoat_thu_muc()
    {
        var root = Path.Combine(Path.GetTempPath(), "culinary-test-" + Guid.NewGuid().ToString("N"));
        var storage = new LocalFileStorageService(new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?> { ["Storage:Root"] = root }).Build());
        try
        {
            var url = await storage.SaveAsAsync(new MemoryStream([1, 2, 3]), "a/b.txt", "text/plain", CancellationToken.None);
            Assert.Equal("/uploads/a/b.txt", url);
            await using (var opened = await storage.OpenReadAsync(url, CancellationToken.None))
                Assert.NotNull(opened);
            Assert.Null(await storage.OpenReadAsync("/uploads/../../Windows/win.ini", CancellationToken.None));
            Assert.Null(await storage.OpenReadAsync("https://example.com/a.jpg", CancellationToken.None));

            await storage.DeleteAsync(url);
            Assert.Null(await storage.OpenReadAsync(url, CancellationToken.None));
        }
        finally
        {
            if (Directory.Exists(root)) Directory.Delete(root, true);
        }
    }

    [Fact]
    public async Task Cache_chi_goi_database_mot_lan_va_xoa_duoc()
    {
        var cache = new DistributedCacheService(
            new MemoryDistributedCache(Options.Create(new MemoryDistributedCacheOptions())), NullLogger<DistributedCacheService>.Instance);
        var calls = 0;
        Task<List<string>> Load(CancellationToken _) { calls++; return Task.FromResult(new List<string> { "Phở" }); }

        await cache.GetOrCreateAsync(CacheKeys.Categories, Load, TimeSpan.FromMinutes(30), CancellationToken.None);
        var second = await cache.GetOrCreateAsync(CacheKeys.Categories, Load, TimeSpan.FromMinutes(30), CancellationToken.None);
        Assert.Equal(1, calls);
        Assert.Equal(["Phở"], second);

        await cache.RemoveAsync(CacheKeys.Categories);
        await cache.GetOrCreateAsync(CacheKeys.Categories, Load, TimeSpan.FromMinutes(30), CancellationToken.None);
        Assert.Equal(2, calls);
    }

    [Fact]
    public void Dia_chi_MinIO_dung_bucket_cong_khai()
    {
        var options = Options.Create(new MinioOptions { PublicBaseUrl = "http://localhost:9000/culinary/" });
        var storage = new MinioFileStorageService(null!, options, NullLogger<MinioFileStorageService>.Instance);
        Assert.Equal("http://localhost:9000/culinary/sitemap.xml", storage.UrlOf("sitemap.xml"));
    }
}
