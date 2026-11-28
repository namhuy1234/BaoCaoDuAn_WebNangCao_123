using CulinaryBlog.Application.Common;
using Microsoft.Extensions.Configuration;

namespace CulinaryBlog.Infrastructure.Storage;

/// <summary>
/// Lưu file trên đĩa máy chủ, phục vụ qua /uploads. Dùng khi Storage:Provider = "Local"
/// (ví dụ chạy không có Docker); mặc định hệ thống dùng MinIO.
/// </summary>
public class LocalFileStorageService(IConfiguration configuration) : IFileStorageService
{
    private const string Prefix = "/uploads/";
    private readonly string _root = Path.GetFullPath(configuration["Storage:Root"] ?? "uploads");

    public async Task<string> SaveAsync(Stream content, string folder, string extension, CancellationToken cancellationToken)
        => await SaveAsAsync(content, $"{folder.Replace('\\', '/')}/{Guid.NewGuid():N}{extension}", "", cancellationToken);

    public async Task<string> SaveAsAsync(Stream content, string key, string contentType, CancellationToken cancellationToken)
    {
        var path = PathOf(UrlOf(key)) ?? throw new ArgumentException("Khóa file không hợp lệ.", nameof(key));
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        await using var file = File.Create(path);
        await content.CopyToAsync(file, cancellationToken);
        return UrlOf(key);
    }

    public Task<Stream?> OpenReadAsync(string url, CancellationToken cancellationToken)
    {
        var path = PathOf(url);
        return Task.FromResult<Stream?>(path is not null && File.Exists(path) ? File.OpenRead(path) : null);
    }

    public string UrlOf(string key) => Prefix + key.TrimStart('/');

    public Task DeleteAsync(string url, CancellationToken cancellationToken = default)
    {
        var path = PathOf(url);
        if (path is not null && File.Exists(path))
            File.Delete(path);
        return Task.CompletedTask;
    }

    /// <summary>Đổi địa chỉ /uploads/... thành đường dẫn trên đĩa; chặn "../" thoát khỏi thư mục lưu trữ.</summary>
    private string? PathOf(string url)
    {
        if (!url.StartsWith(Prefix, StringComparison.Ordinal)) return null;
        var path = Path.GetFullPath(Path.Combine(_root, url[Prefix.Length..]));
        return path.StartsWith(_root + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) ? path : null;
    }
}
