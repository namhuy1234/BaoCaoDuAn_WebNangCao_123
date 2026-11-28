namespace CulinaryBlog.Application.Common;

/// <summary>
/// Kho lưu file (FR-FILE-001, 002). Tầng Application chỉ biết interface này nên đổi nơi lưu
/// (MinIO hoặc đĩa máy chủ, chọn bằng Storage:Provider) không phải sửa nghiệp vụ.
/// </summary>
public interface IFileStorageService
{
    /// <summary>Lưu file với tên ngẫu nhiên trong thư mục, trả về địa chỉ công khai.</summary>
    Task<string> SaveAsync(Stream content, string folder, string extension, CancellationToken cancellationToken);

    /// <summary>Lưu (ghi đè) với tên cố định, ví dụ "sitemap.xml"; trả về địa chỉ công khai.</summary>
    Task<string> SaveAsAsync(Stream content, string key, string contentType, CancellationToken cancellationToken);

    /// <summary>Mở file do kho này quản lý; địa chỉ lạ hoặc file không tồn tại thì trả về null.</summary>
    Task<Stream?> OpenReadAsync(string url, CancellationToken cancellationToken);

    /// <summary>Địa chỉ công khai của một khóa cố định.</summary>
    string UrlOf(string key);

    /// <summary>Xóa file do kho này quản lý; địa chỉ ngoài (ví dụ ảnh Google) thì bỏ qua.</summary>
    Task DeleteAsync(string url, CancellationToken cancellationToken = default);
}
