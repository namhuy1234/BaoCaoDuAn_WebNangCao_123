using CulinaryBlog.Application.Common;
using Npgsql;
using OpenTelemetry.Metrics;
using OpenTelemetry.Resources;
using OpenTelemetry.Trace;

namespace CulinaryBlog.API.Services;

/// <summary>
/// FR-OBS-003: OpenTelemetry thu thập trace (mỗi request đi qua API, câu SQL tới PostgreSQL, lời gọi HTTP ra ngoài)
/// và chỉ số (số request, thời gian xử lý, số bài đăng, số ảnh tải lên).
/// Trace gửi tới Jaeger qua OTLP (xem tại http://localhost:16686); chỉ số đọc được ở /metrics (định dạng Prometheus).
/// </summary>
public static class ObservabilitySetup
{
    public static WebApplicationBuilder AddObservability(this WebApplicationBuilder builder)
    {
        var otlp = builder.Configuration["OpenTelemetry:OtlpEndpoint"];

        builder.Services.AddOpenTelemetry()
            .ConfigureResource(r => r.AddService("CulinaryBlog.API", serviceVersion: "1.0.0"))
            .WithTracing(t =>
            {
                t.AddAspNetCoreInstrumentation(o =>
                        // Không ghi trace cho health check và /metrics để dữ liệu gọn.
                        o.Filter = ctx => !ctx.Request.Path.StartsWithSegments("/health") &&
                                          !ctx.Request.Path.StartsWithSegments("/metrics"))
                    .AddHttpClientInstrumentation()
                    .AddNpgsql()
                    .AddSource(AppMetrics.Name);
                if (!string.IsNullOrWhiteSpace(otlp))
                    t.AddOtlpExporter(o => o.Endpoint = new Uri(otlp));
            })
            .WithMetrics(m => m
                .AddAspNetCoreInstrumentation()
                .AddHttpClientInstrumentation()
                .AddRuntimeInstrumentation()
                .AddMeter(AppMetrics.Name)
                .AddPrometheusExporter());

        return builder;
    }
}
