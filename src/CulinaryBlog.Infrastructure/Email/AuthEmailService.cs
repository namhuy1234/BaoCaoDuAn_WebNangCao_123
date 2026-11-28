using CulinaryBlog.Application.Common;
using CulinaryBlog.Infrastructure.Jobs;
using Hangfire;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace CulinaryBlog.Infrastructure.Email;

public class EmailOptions
{
    /// <summary>Địa chỉ frontend, dùng để dựng liên kết trong email.</summary>
    public string FrontendBaseUrl { get; set; } = "http://localhost:3000";
    public string From { get; set; } = "no-reply@culinaryblog.local";

    /// <summary>Để trống thì không gửi (khi phát triển chỉ ghi nội dung vào log).</summary>
    public string? SmtpHost { get; set; }
    public int SmtpPort { get; set; } = 1025;
    public bool SmtpSsl { get; set; }
    public string? SmtpUser { get; set; }
    public string? SmtpPassword { get; set; }
}

public record EmailMessage(string To, string Subject, string HtmlBody);

/// <summary>
/// Dựng email rồi đưa vào hàng đợi Hangfire (FR-JOB-001), không chờ gửi SMTP. Nhờ vậy "quên mật khẩu" trả về
/// cùng tốc độ dù email có tài khoản hay không (không lộ email đã đăng ký qua thời gian phản hồi).
/// </summary>
public class AuthEmailService(IOptions<EmailOptions> options, IBackgroundJobClient jobs, ILogger<AuthEmailService> logger)
    : IAuthEmailService
{
    private readonly EmailOptions _options = options.Value;
    private string Site => _options.FrontendBaseUrl.TrimEnd('/');

    public Task SendWelcomeAsync(string email, string displayName, CancellationToken cancellationToken = default)
    {
        const string subject = "Chào mừng bạn đến với Culinary Blog";
        var html = EmailTemplates.Render("welcome", subject, "Tài khoản tác giả của bạn đã sẵn sàng.",
            new Dictionary<string, string>
            {
                ["DisplayName"] = displayName,
                ["SiteUrl"] = Site,
                ["DashboardUrl"] = $"{Site}/dashboard"
            });

        Enqueue(new EmailMessage(email, subject, html));
        return Task.CompletedTask;
    }

    public Task SendPasswordResetAsync(string email, string displayName, string resetToken, CancellationToken cancellationToken = default)
    {
        const string subject = "Đặt lại mật khẩu Culinary Blog";
        var link = $"{Site}/reset-password" +
                   $"?email={Uri.EscapeDataString(email)}&token={Uri.EscapeDataString(resetToken)}";

        var html = EmailTemplates.Render("reset-password", subject, "Liên kết đặt mật khẩu mới, hiệu lực 30 phút.",
            new Dictionary<string, string>
            {
                ["DisplayName"] = displayName,
                ["SiteUrl"] = Site,
                ["ResetUrl"] = link
            });

        Enqueue(new EmailMessage(email, subject, html));
        return Task.CompletedTask;
    }

    private void Enqueue(EmailMessage message)
    {
        var id = jobs.Enqueue<EmailJob>(job => job.SendAsync(message, CancellationToken.None));
        logger.LogInformation("Đã đưa email \"{Subject}\" vào hàng đợi (job {JobId})", message.Subject, id);
    }
}
