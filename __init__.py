"""
Analytics Package
Пакет для работы с аналитикой и визуализацией данных.
"""

from .metrics import (
    MetricsCollector,
    EventTracker,
    PerformanceMonitor,
    metrics_collector,
    event_tracker,
    performance_monitor,
    get_analytics_summary,
)

from .charts import (
    ChartBuilder,
    TimeSeriesChart,
    CategoryChart,
    DashboardComposer,
    AnalyticsRenderer,
)

__all__ = [
    'MetricsCollector',
    'EventTracker',
    'PerformanceMonitor',
    'metrics_collector',
    'event_tracker',
    'performance_monitor',
    'get_analytics_summary',
    'ChartBuilder',
    'TimeSeriesChart',
    'CategoryChart',
    'DashboardComposer',
    'AnalyticsRenderer',
]

__version__ = '1.0.0'
