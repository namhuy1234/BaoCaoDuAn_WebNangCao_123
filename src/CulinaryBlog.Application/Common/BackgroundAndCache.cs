using System.Diagnostics;
using System.Diagnostics.Metrics;

namespace CulinaryBlog.Application.Common;

/// <summary>Đưa việc tốn thời gian ra hàng đợi chạy nền (FR-JOB), cài đặt bằng Hangfire ở Infrastructure.</summary>
public interface IBackgroundJobs
{
    /// <summary>FR-JOB-002: tạo ảnh thu nhỏ 300x300 và ảnh vừa 800x600 cho ảnh vừa tải lên.</summary>
    void EnqueueImageResize(Guid imageId);
}

/// <summary>Cache phân tán (Redis, NFR-PERF-003). Không cấu hình Redis thì Infrastructure dùng cache bộ nhớ.</summary>
public interface ICacheService
{
    Task<T> GetOrCreateAsync<T>(string key, Func<CancellationToken, Task<T>> factory, TimeSpan ttl, CancellationToken cancellationToken);
    Task RemoveAsync(string key, CancellationToken cancellationToken = default);

    /// <summary>Phiên bản hiện tại của một nhóm cache; đưa vào khóa cache để đổi phiên bản là bỏ cả nhóm.</summary>
    Task<string> GetVersionAsync(string scope, CancellationToken cancellationToken = default);

    /// <summary>Đổi phiên bản: mọi khóa cũ của nhóm không còn được đọc và tự hết hạn.</summary>
    Task BumpVersionAsync(string scope, CancellationToken cancellationToken = default);
}

public static class CacheKeys
{
    /// <summary>Danh sách danh mục kèm số bài: TTL 30 phút, xóa ngay khi danh mục hoặc bài thay đổi.</summary>
    public const string Categories = "categories:all";

    /// <summary>Nhóm cache trang công khai: danh sách, tìm kiếm, chi tiết công thức (TTL 5 phút).</summary>
    public const string Recipes = "recipes";
    public static readonly TimeSpan RecipesTtl = TimeSpan.FromMinutes(5);
}

/// <summary>
/// Trace và chỉ số nghiệp vụ (FR-OBS-003) bằng API có sẵn của .NET (System.Diagnostics).
/// OpenTelemetry ở tầng API thu thập và gửi đi, nên Application không phụ thuộc thư viện ngoài.
/// </summary>
public static class AppMetrics
{
    public const string Name = "CulinaryBlog";
    public static readonly ActivitySource Activity = new(Name);
    private static readonly Meter Meter = new(Name);

    public static readonly Counter<long> RecipesPublished =
        Meter.CreateCounter<long>("culinary.recipes.published", description: "Số lần đăng công thức");
    public static readonly Counter<long> ImagesUploaded =
        Meter.CreateCounter<long>("culinary.images.uploaded", description: "Số ảnh tải lên");
    public static readonly Counter<long> UsersRegistered =
        Meter.CreateCounter<long>("culinary.users.registered", description: "Số tài khoản đăng ký");
}
