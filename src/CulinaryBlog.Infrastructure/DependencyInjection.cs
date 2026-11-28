using CulinaryBlog.Application.Auth;
using CulinaryBlog.Application.Common;
using CulinaryBlog.Infrastructure.Email;
using CulinaryBlog.Infrastructure.Storage;
using CulinaryBlog.Domain.Repositories;
using CulinaryBlog.Infrastructure.Persistence.Repositories;
using CulinaryBlog.Infrastructure.Identity;
using CulinaryBlog.Infrastructure.Persistence;
using CulinaryBlog.Infrastructure.Persistence.Interceptors;
using CulinaryBlog.Infrastructure.Persistence.Seed;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using CulinaryBlog.Application.Admin;
using CulinaryBlog.Application.Users;
using CulinaryBlog.Infrastructure.Logging;
using CulinaryBlog.Infrastructure.Caching;
using CulinaryBlog.Infrastructure.Jobs;
using Hangfire;
using Hangfire.PostgreSql;
using Minio;

namespace CulinaryBlog.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddInfrastructure(this IServiceCollection services, IConfiguration configuration)
    {
        var connectionString = configuration.GetConnectionString("Default")
            ?? throw new InvalidOperationException("Thiếu chuỗi kết nối 'ConnectionStrings:Default'.");

        services.AddSingleton<AuditInterceptor>();
        services.AddSingleton<CacheInvalidationInterceptor>();
        services.AddDbContext<CulinaryBlogDbContext>((provider, options) => options
            .UseNpgsql(connectionString)
            .AddInterceptors(provider.GetRequiredService<AuditInterceptor>(), provider.GetRequiredService<CacheInvalidationInterceptor>()));

        // NFR-PERF-003: cache Redis; chưa cấu hình Redis (ví dụ unit test) thì dùng cache bộ nhớ.
        var redis = configuration.GetConnectionString("Redis");
        if (string.IsNullOrWhiteSpace(redis)) services.AddDistributedMemoryCache();
        else services.AddStackExchangeRedisCache(o => { o.Configuration = redis; o.InstanceName = "culinary:"; });
        services.AddSingleton<ICacheService, DistributedCacheService>();

        services.AddIdentityCore<ApplicationUser>(options =>
            {
                options.User.RequireUniqueEmail = true;
                options.Password.RequiredLength = 8;
                options.Lockout.MaxFailedAccessAttempts = 5;
                options.Lockout.DefaultLockoutTimeSpan = TimeSpan.FromMinutes(15);
            })
            .AddRoles<IdentityRole>()
            .AddEntityFrameworkStores<CulinaryBlogDbContext>()
            .AddDefaultTokenProviders();

        // Token đặt lại mật khẩu: hết hạn sau 30 phút; gắn với SecurityStamp nên dùng xong là hết hiệu lực.
        services.AddDataProtection();
        services.Configure<DataProtectionTokenProviderOptions>(o => o.TokenLifespan = TimeSpan.FromMinutes(30));
        services.Configure<EmailOptions>(configuration.GetSection("Email"));
        // FR-JOB: Hangfire lưu hàng đợi trong PostgreSQL (schema "hangfire"), 2 luồng xử lý trong cùng tiến trình API.
        services.AddHangfire(c => c
            .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
            .UseSimpleAssemblyNameTypeSerializer()
            .UseRecommendedSerializerSettings()
            .UsePostgreSqlStorage(o => o.UseNpgsqlConnection(connectionString)));
        if (configuration.GetValue("Jobs:RunServer", true))
            services.AddHangfireServer(o => o.WorkerCount = 2);
        services.AddScoped<IBackgroundJobs, HangfireBackgroundJobs>();
        services.AddScoped<EmailJob>();
        services.AddScoped<RecipeImageResizeJob>();
        services.AddScoped<SitemapJob>();
        services.AddScoped<IAuthEmailService, AuthEmailService>();

        services.AddScoped<ICategoryRepository, CategoryRepository>();
        services.AddScoped<IRecipeRepository, RecipeRepository>();
        services.AddScoped<IUnitOfWork, UnitOfWork>();
        services.AddScoped<IUserReader, UserReader>();
        services.AddScoped<IRefreshTokenRepository, RefreshTokenRepository>();
        services.AddScoped<IIdentityService, IdentityService>();
        services.AddScoped<ITokenService, TokenService>();
        services.AddScoped<IGoogleTokenVerifier, GoogleTokenVerifier>();
        // FR-FILE: mặc định MinIO (S3); Storage:Provider = "Local" thì lưu trên đĩa máy chủ.
        if (string.Equals(configuration["Storage:Provider"], "Local", StringComparison.OrdinalIgnoreCase))
            services.AddScoped<IFileStorageService, LocalFileStorageService>();
        else
        {
            services.Configure<MinioOptions>(configuration.GetSection(MinioOptions.Section));
            var minio = configuration.GetSection(MinioOptions.Section).Get<MinioOptions>() ?? new MinioOptions();
            services.AddMinio(c => c.WithEndpoint(minio.Endpoint).WithCredentials(minio.AccessKey, minio.SecretKey).WithSSL(minio.UseSsl).Build());
            services.AddScoped<IFileStorageService, MinioFileStorageService>();
        }
        services.AddScoped<DbSeeder>();

        // Lab 8: quản lý người dùng và đọc nhật ký hệ thống.
        services.TryAddSingleton(TimeProvider.System);
        services.AddScoped<IUserAdminService, UserAdminService>();
        services.AddSingleton<IAccessBlocklist, AccessBlocklist>();
        services.AddSingleton<ISystemLogReader, SystemLogReader>();

        return services;
    }
}
