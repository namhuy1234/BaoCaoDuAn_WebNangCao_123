using CulinaryBlog.Application.Common;
using CulinaryBlog.Domain.Repositories;
using MediatR;

namespace CulinaryBlog.Application.Categories;

public record GetCategoriesQuery : IRequest<IReadOnlyList<CategoryDto>>;

public class GetCategoriesHandler(IUnitOfWork unitOfWork, ICacheService cache)
    : IRequestHandler<GetCategoriesQuery, IReadOnlyList<CategoryDto>>
{
    public async Task<IReadOnlyList<CategoryDto>> Handle(GetCategoriesQuery request, CancellationToken cancellationToken)
    {
        // Cache Redis 30 phút (NFR-PERF-003); EF interceptor xóa cache khi danh mục hoặc bài thay đổi.
        return await cache.GetOrCreateAsync(CacheKeys.Categories, async ct =>
        {
            var rows = await unitOfWork.Categories.GetAllWithRecipeCountAsync(ct);
            return (IReadOnlyList<CategoryDto>)rows.Select(x => new CategoryDto(
                x.Category.Id, x.Category.Name, x.Category.Slug,
                x.Category.Description, x.Category.ImageUrl, x.RecipeCount))
            .ToList();
        }, TimeSpan.FromMinutes(30), cancellationToken);
    }
}
