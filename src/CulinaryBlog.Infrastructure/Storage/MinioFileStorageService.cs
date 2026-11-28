using CulinaryBlog.Application.Common;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;
using Minio;
using Minio.DataModel.Args;
using Minio.Exceptions;

namespace CulinaryBlog.Infrastructure.Storage;

public class MinioOptions
{
    public const string Section = "Storage:Minio";
    /// <summary>Địa chỉ API S3 của MinIO, ví dụ 127.0.0.1:9000.</summary>
    public string Endpoint { get; set; } = "127.0.0.1:9000";
    public string AccessKey { get; set; } = "culinary";
    public string SecretKey { get; set; } = "culinary_dev_only";
    public string Bucket { get; set; } = "culinary";
    public bool UseSsl { get; set; }
    /// <summary>Địa chỉ trình duyệt dùng để tải file, ví dụ http://localhost:9000/culinary.</summary>
    public string PublicBaseUrl { get; set; } = "http://localhost:9000/culinary";
}

/// <summary>
/// Lưu file trên MinIO – kho đối tượng tương thích Amazon S3 (FR-FILE-001, 002).
/// Bucket được tạo tự động lần đầu với quyền đọc công khai để trình duyệt hiển thị ảnh trực tiếp.
/// </summary>
public class MinioFileStorageService(IMinioClient minio, IOptions<MinioOptions> options, ILogger<MinioFileStorageService> logger)
    : IFileStorageService
{
    private static readonly SemaphoreSlim BucketLock = new(1, 1);
    private static volatile bool _bucketReady;
    private readonly MinioOptions _o = options.Value;
    private string Base => _o.PublicBaseUrl.TrimEnd('/') + "/";

    public Task<string> SaveAsync(Stream content, string folder, string extension, CancellationToken cancellationToken)
        => SaveAsAsync(content, $"{folder.Replace('\\', '/')}/{Guid.NewGuid():N}{extension}", ContentTypeOf(extension), cancellationToken);

    public async Task<string> SaveAsAsync(Stream content, string key, string contentType, CancellationToken cancellationToken)
    {
        await EnsureBucketAsync(cancellationToken);
        // SDK cần biết kích thước: stream không tua được thì chép vào bộ nhớ trước.
        var data = content;
        if (!content.CanSeek)
        {
            data = new MemoryStream();
            await content.CopyToAsync(data, cancellationToken);
            data.Position = 0;
        }

        await minio.PutObjectAsync(new PutObjectArgs()
            .WithBucket(_o.Bucket).WithObject(key)
            .WithStreamData(data).WithObjectSize(data.Length - data.Position)
            .WithContentType(string.IsNullOrEmpty(contentType) ? "application/octet-stream" : contentType), cancellationToken);
        return UrlOf(key);
    }

    public async Task<Stream?> OpenReadAsync(string url, CancellationToken cancellationToken)
    {
        if (KeyOf(url) is not { } key) return null;
        var buffer = new MemoryStream();
        try
        {
            await minio.GetObjectAsync(new GetObjectArgs().WithBucket(_o.Bucket).WithObject(key)
                .WithCallbackStream(s => s.CopyTo(buffer)), cancellationToken);
        }
        catch (ObjectNotFoundException)
        {
            return null;
        }
        buffer.Position = 0;
        return buffer;
    }

    public string UrlOf(string key) => Base + key.TrimStart('/');

    public async Task DeleteAsync(string url, CancellationToken cancellationToken = default)
    {
        if (KeyOf(url) is not { } key) return;
        try
        {
            await minio.RemoveObjectAsync(new RemoveObjectArgs().WithBucket(_o.Bucket).WithObject(key), cancellationToken);
        }
        catch (MinioException ex)
        {
            // Xóa file chỉ là dọn dẹp: lỗi không được làm hỏng thao tác chính của người dùng.
            logger.LogWarning(ex, "Không xóa được {Key} trên MinIO", key);
        }
    }

    /// <summary>Chỉ nhận địa chỉ thuộc bucket của hệ thống; chặn "../".</summary>
    private string? KeyOf(string url)
        => url.StartsWith(Base, StringComparison.Ordinal) && !url.Contains("..", StringComparison.Ordinal) ? url[Base.Length..] : null;

    private async Task EnsureBucketAsync(CancellationToken cancellationToken)
    {
        if (_bucketReady) return;
        await BucketLock.WaitAsync(cancellationToken);
        try
        {
            if (_bucketReady) return;
            if (!await minio.BucketExistsAsync(new BucketExistsArgs().WithBucket(_o.Bucket), cancellationToken))
                await minio.MakeBucketAsync(new MakeBucketArgs().WithBucket(_o.Bucket), cancellationToken);

            // Chính sách: ai cũng được ĐỌC file (để hiện ảnh), chỉ backend có khóa mới được ghi, xóa.
            var policy = $$"""
                {"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"AWS":["*"]},
                "Action":["s3:GetObject"],"Resource":["arn:aws:s3:::{{_o.Bucket}}/*"]}]}
                """;
            await minio.SetPolicyAsync(new SetPolicyArgs().WithBucket(_o.Bucket).WithPolicy(policy), cancellationToken);
            _bucketReady = true;
            logger.LogInformation("MinIO sẵn sàng: bucket {Bucket} cho phép đọc công khai", _o.Bucket);
        }
        finally
        {
            BucketLock.Release();
        }
    }

    private static string ContentTypeOf(string extension) => extension.ToLowerInvariant() switch
    {
        ".jpg" or ".jpeg" => "image/jpeg",
        ".png" => "image/png",
        ".webp" => "image/webp",
        ".avif" => "image/avif",
        ".xml" => "application/xml",
        _ => "application/octet-stream"
    };
}
