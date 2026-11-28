using System.Runtime.CompilerServices;
using System.Text.Json;
using CulinaryBlog.Application.Common;
using CulinaryBlog.Domain.Entities;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;
using Microsoft.Extensions.Caching.Distributed;
using Microsoft.Extensions.Logging;

namespace CulinaryBlog.Infrastructure.Caching;

/// <summary>
/// Cache trên IDistributedCache: Redis khi có ConnectionStrings:Redis, không thì cache bộ nhớ.
/// Redis lỗi thì đọc thẳng database (cache chỉ để nhanh hơn, không được làm hỏng chức năng).
/// </summary>
public class DistributedCacheService(IDistributedCache cache, ILogger<DistributedCacheService> logger) : ICacheService
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public async Task<T> GetOrCreateAsync<T>(string key, Func<CancellationToken, Task<T>> factory, TimeSpan ttl, CancellationToken cancellationToken)
    {
        try
        {
            var bytes = await cache.GetAsync(key, cancellationToken);
            if (bytes is not null)
                return JsonSerializer.Deserialize<T>(bytes, Json)!;
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            logger.LogWarning(ex, "Đọc cache {Key} lỗi, lấy từ database", key);
        }

        var value = await factory(cancellationToken);
        try
        {
            await cache.SetAsync(key, JsonSerializer.SerializeToUtf8Bytes(value, Json),
                new DistributedCacheEntryOptions { AbsoluteExpirationRelativeToNow = ttl }, cancellationToken);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            logger.LogWarning(ex, "Ghi cache {Key} lỗi", key);
        }
        return value;
    }

    public async Task<string> GetVersionAsync(string scope, CancellationToken cancellationToken = default)
    {
        try
        {
            var version = await cache.GetStringAsync($"version:{scope}", cancellationToken);
            if (version is not null) return version;
            version = Guid.NewGuid().ToString("N")[..8];
            await cache.SetStringAsync($"version:{scope}", version, cancellationToken);
            return version;
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            logger.LogWarning(ex, "Đọc phiên bản cache {Scope} lỗi", scope);
            return Guid.NewGuid().ToString("N"); // khóa mới hoàn toàn: coi như không có cache
        }
    }

    public async Task BumpVersionAsync(string scope, CancellationToken cancellationToken = default)
    {
        try
        {
            await cache.SetStringAsync($"version:{scope}", Guid.NewGuid().ToString("N")[..8], cancellationToken);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            logger.LogWarning(ex, "Đổi phiên bản cache {Scope} lỗi", scope);
        }
    }

    public async Task RemoveAsync(string key, CancellationToken cancellationToken = default)
    {
        try
        {
            await cache.RemoveAsync(key, cancellationToken);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            logger.LogWarning(ex, "Xóa cache {Key} lỗi", key);
        }
    }
}

/// <summary>
/// Xóa cache danh mục sau mỗi lần lưu có đổi danh mục hoặc đổi bài (thêm, xóa, đổi trạng thái, đổi danh mục)
/// vì danh sách danh mục có số bài đã đăng. Đặt ở một chỗ nên không handler nào quên xóa cache.
/// </summary>
public class CacheInvalidationInterceptor(ICacheService cache) : SaveChangesInterceptor
{
    private static readonly ConditionalWeakTable<DbContext, StrongBox<(bool Categories, bool Recipes)>> Pending = [];

    public override ValueTask<InterceptionResult<int>> SavingChangesAsync(
        DbContextEventData eventData, InterceptionResult<int> result, CancellationToken cancellationToken = default)
    {
        if (eventData.Context is { } context)
            Pending.GetOrCreateValue(context).Value = (AffectsCategories(context), AffectsRecipes(context));
        return base.SavingChangesAsync(eventData, result, cancellationToken);
    }

    public override async ValueTask<int> SavedChangesAsync(
        SaveChangesCompletedEventData eventData, int result, CancellationToken cancellationToken = default)
    {
        if (eventData.Context is { } context && Pending.TryGetValue(context, out var flag))
        {
            var (categories, recipes) = flag.Value;
            flag.Value = (false, false);
            if (categories) await cache.RemoveAsync(CacheKeys.Categories, cancellationToken);
            // Bài, nguyên liệu, bước, ảnh hoặc danh mục đổi: bỏ toàn bộ cache trang công khai.
            if (recipes) await cache.BumpVersionAsync(CacheKeys.Recipes, cancellationToken);
        }
        return await base.SavedChangesAsync(eventData, result, cancellationToken);
    }

    internal static bool AffectsRecipes(DbContext context) => context.ChangeTracker.Entries().Any(e =>
        e.Entity is Recipe or RecipeIngredient or RecipeStep or RecipeImage or Category &&
        e.State is EntityState.Added or EntityState.Modified or EntityState.Deleted);

    internal static bool AffectsCategories(DbContext context) => context.ChangeTracker.Entries().Any(e =>
        e.Entity switch
        {
            Category => e.State is EntityState.Added or EntityState.Modified or EntityState.Deleted,
            Recipe => e.State is EntityState.Added or EntityState.Deleted ||
                      (e.State == EntityState.Modified && (e.Property(nameof(Recipe.Status)).IsModified ||
                                                           e.Property(nameof(Recipe.IsDeleted)).IsModified ||
                                                           e.Property(nameof(Recipe.CategoryId)).IsModified)),
            _ => false
        });
}
