using System.Net;
using System.Net.Mail;
using System.Text;
using System.Xml.Linq;
using CulinaryBlog.Application.Common;
using CulinaryBlog.Domain.Enums;
using CulinaryBlog.Infrastructure.Email;
using CulinaryBlog.Infrastructure.Persistence;
using Hangfire;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using SkiaSharp;

namespace CulinaryBlog.Infrastructure.Jobs;

/// <summary>Đưa việc vào hàng đợi Hangfire (lưu trong PostgreSQL nên khởi động lại máy chủ không mất việc).</summary>
public class HangfireBackgroundJobs(IBackgroundJobClient client) : IBackgroundJobs
{
    public void EnqueueImageResize(Guid imageId)
        => client.Enqueue<RecipeImageResizeJob>(job => job.RunAsync(imageId, CancellationToken.None));
}

/// <summary>
/// FR-JOB-001: gửi email (chào mừng, đặt lại mật khẩu) qua SMTP. Hangfire tự thử lại tối đa 3 lần
/// nếu máy chủ email lỗi tạm thời; lần nào cũng lỗi thì việc nằm ở mục Failed trên trang /hangfire.
/// </summary>
public class EmailJob(IOptions<EmailOptions> options, IHostEnvironment environment, ILogger<EmailJob> logger)
{
    private readonly EmailOptions _options = options.Value;

    [AutomaticRetry(Attempts = 3)]
    public async Task SendAsync(EmailMessage message, CancellationToken cancellationToken)
    {
        if (string.IsNullOrWhiteSpace(_options.SmtpHost))
        {
            // Email chứa token bí mật: chỉ ghi ra log ở máy phát triển, không bao giờ ở production.
            if (environment.IsDevelopment())
                logger.LogWarning("Chưa cấu hình Email:SmtpHost, email tới {To}:\n{Html}", message.To, message.HtmlBody);
            else
                logger.LogError("Chưa cấu hình Email:SmtpHost, không gửi được email tới {To}", message.To);
            return;
        }

        using var mail = new MailMessage(_options.From, message.To, message.Subject, message.HtmlBody) { IsBodyHtml = true };
        using var client = new SmtpClient(_options.SmtpHost, _options.SmtpPort) { EnableSsl = _options.SmtpSsl };
        if (!string.IsNullOrEmpty(_options.SmtpUser))
            client.Credentials = new NetworkCredential(_options.SmtpUser, _options.SmtpPassword);

        await client.SendMailAsync(mail, cancellationToken);
        logger.LogInformation("Đã gửi email \"{Subject}\" tới {To}", message.Subject, message.To);
    }
}

/// <summary>
/// FR-JOB-002: từ ảnh gốc tạo ảnh vừa (tối đa 800x600, giữ tỉ lệ) cho thẻ danh sách
/// và ảnh thu nhỏ 300x300 (cắt vuông giữa ảnh), rồi lưu đường dẫn vào RecipeImage.
/// </summary>
public class RecipeImageResizeJob(CulinaryBlogDbContext db, IFileStorageService storage, ICacheService cache, ILogger<RecipeImageResizeJob> logger)
{
    [AutomaticRetry(Attempts = 3)]
    public async Task RunAsync(Guid imageId, CancellationToken cancellationToken)
    {
        var image = await db.RecipeImages.AsNoTracking().FirstOrDefaultAsync(i => i.Id == imageId, cancellationToken);
        if (image is null || image.ThumbnailUrl is not null) return; // ảnh đã xóa hoặc đã xử lý

        await using var original = await storage.OpenReadAsync(image.OriginalUrl, cancellationToken);
        if (original is null)
        {
            logger.LogWarning("Không đọc được ảnh gốc {Url}", image.OriginalUrl);
            return;
        }

        using var source = SKBitmap.Decode(original);
        if (source is null)
        {
            logger.LogWarning("Không giải mã được ảnh {Url} (định dạng chưa hỗ trợ thu nhỏ)", image.OriginalUrl);
            return;
        }

        var folder = $"recipes/{image.RecipeId}";
        var medium = await SaveAsync(FitInside(source, 800, 600), folder, cancellationToken);
        var thumb = await SaveAsync(CropSquare(source, 300), folder, cancellationToken);

        // Chỉ ghi hai cột đường dẫn, không đổi RowVersion: người dùng đang sửa ảnh (đặt ảnh bìa, xóa)
        // cùng lúc với job sẽ không bị báo 409 "dữ liệu đã bị người khác thay đổi".
        var updated = await db.RecipeImages.Where(i => i.Id == imageId)
            .ExecuteUpdateAsync(u => u.SetProperty(i => i.MediumUrl, medium).SetProperty(i => i.ThumbnailUrl, thumb), cancellationToken);
        if (updated == 0)
        {
            // Ảnh bị xóa trong lúc đang thu nhỏ: dọn hai file vừa tạo.
            await storage.DeleteAsync(medium, cancellationToken);
            await storage.DeleteAsync(thumb, cancellationToken);
            return;
        }
        // ExecuteUpdate không đi qua SaveChanges nên tự bỏ cache trang công khai.
        await cache.BumpVersionAsync(CacheKeys.Recipes, cancellationToken);
        logger.LogInformation("Đã tạo ảnh vừa và ảnh thu nhỏ cho ảnh {ImageId}", imageId);
    }

    private static readonly SKSamplingOptions Quality = new(SKCubicResampler.Mitchell);

    /// <summary>Thu nhỏ vừa khung (giữ tỉ lệ, không phóng to ảnh nhỏ).</summary>
    internal static SKBitmap FitInside(SKBitmap source, int maxWidth, int maxHeight)
    {
        var scale = Math.Min(1.0, Math.Min((double)maxWidth / source.Width, (double)maxHeight / source.Height));
        var info = new SKImageInfo(Math.Max(1, (int)Math.Round(source.Width * scale)), Math.Max(1, (int)Math.Round(source.Height * scale)));
        return source.Resize(info, Quality);
    }

    /// <summary>Cắt hình vuông ở giữa ảnh rồi thu về size x size.</summary>
    internal static SKBitmap CropSquare(SKBitmap source, int size)
    {
        var side = Math.Min(source.Width, source.Height);
        var crop = SKRectI.Create((source.Width - side) / 2, (source.Height - side) / 2, side, side);
        using var square = new SKBitmap();
        source.ExtractSubset(square, crop);
        return square.Resize(new SKImageInfo(size, size), Quality);
    }

    private async Task<string> SaveAsync(SKBitmap bitmap, string folder, CancellationToken cancellationToken)
    {
        using (bitmap)
        using (var encoded = bitmap.Encode(SKEncodedImageFormat.Jpeg, 80))
        using (var output = new MemoryStream(encoded.ToArray()))
            return await storage.SaveAsync(output, folder, ".jpg", cancellationToken);
    }
}

/// <summary>
/// FR-JOB-003: mỗi ngày lúc 02:00 UTC tạo sitemap.xml (trang chủ, danh mục, mọi công thức đã đăng)
/// và lưu vào kho file; API phục vụ ở /sitemap.xml.
/// </summary>
public class SitemapJob(CulinaryBlogDbContext db, IFileStorageService storage, IOptions<EmailOptions> site, ILogger<SitemapJob> logger)
{
    public const string Key = "sitemap.xml";
    public const string RecurringId = "sitemap-generation";
    private static readonly XNamespace Ns = "http://www.sitemaps.org/schemas/sitemap/0.9";

    public async Task<string> RunAsync(CancellationToken cancellationToken)
    {
        var baseUrl = site.Value.FrontendBaseUrl.TrimEnd('/');
        var categories = await db.Categories.AsNoTracking().Select(c => c.Slug).ToListAsync(cancellationToken);
        var recipes = await db.Recipes.AsNoTracking()
            .Where(r => r.Status == RecipeStatus.Published)
            .Select(r => new { r.Slug, Updated = r.UpdatedAt ?? r.PublishedAt ?? r.CreatedAt })
            .ToListAsync(cancellationToken);

        XElement Url(string path, DateTime? modified, string freq, string priority) => new(Ns + "url",
            new XElement(Ns + "loc", baseUrl + path),
            modified is null ? null : new XElement(Ns + "lastmod", modified.Value.ToString("yyyy-MM-dd")),
            new XElement(Ns + "changefreq", freq), new XElement(Ns + "priority", priority));

        var xml = new XDocument(new XDeclaration("1.0", "utf-8", null), new XElement(Ns + "urlset",
            Url("/", null, "daily", "1.0"), Url("/recipes", null, "daily", "0.8"), Url("/categories", null, "weekly", "0.8"),
            categories.Select(slug => Url($"/categories/{slug}", null, "weekly", "0.6")),
            recipes.Select(r => Url($"/recipes/{r.Slug}", r.Updated, "weekly", "0.7"))));

        using var stream = new MemoryStream(Encoding.UTF8.GetBytes(xml.Declaration + "\n" + xml.Root));
        var url = await storage.SaveAsAsync(stream, Key, "application/xml", cancellationToken);
        logger.LogInformation("Đã tạo sitemap với {Count} công thức", recipes.Count);
        return url;
    }
}
