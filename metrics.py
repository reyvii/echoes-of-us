"""
Analytics Metrics Module
Координация разработки и согласование архитектуры метрик аналитики.
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from collections import defaultdict


class MetricsCollector:
    """Сборщик метрик для аналитики."""

    def __init__(self):
        self.metrics: Dict[str, List[float]] = defaultdict(list)
        self.timestamps: Dict[str, List[datetime]] = defaultdict(list)
        self.metadata: Dict[str, Any] = {}

    def add_metric(self, metric_name: str, value: float, metadata: Optional[Dict] = None):
        """Добавить метрику с временной меткой."""
        self.metrics[metric_name].append(value)
        self.timestamps[metric_name].append(datetime.now())

        if metadata:
            if metric_name not in self.metadata:
                self.metadata[metric_name] = []
            self.metadata[metric_name].append(metadata)

    def get_metric_stats(self, metric_name: str) -> Dict[str, float]:
        """Получить статистику по метрике."""
        values = self.metrics.get(metric_name, [])

        if not values:
            return {}

        return {
            'count': len(values),
            'min': min(values),
            'max': max(values),
            'avg': sum(values) / len(values),
            'sum': sum(values),
        }

    def get_metrics_by_period(self, metric_name: str, hours: int = 24) -> List[Dict]:
        """Получить метрики за период."""
        now = datetime.now()
        cutoff = now - timedelta(hours=hours)

        result = []
        values = self.metrics.get(metric_name, [])
        timestamps = self.timestamps.get(metric_name, [])

        for value, ts in zip(values, timestamps):
            if ts >= cutoff:
                result.append({
                    'timestamp': ts.isoformat(),
                    'value': value,
                })

        return result

    def export_metrics(self, metric_name: Optional[str] = None) -> Dict:
        """Экспортировать метрики в JSON."""
        if metric_name:
            metrics = {metric_name: self.metrics.get(metric_name, [])}
        else:
            metrics = dict(self.metrics)

        return {
            'exported_at': datetime.now().isoformat(),
            'metrics': metrics,
            'stats': {
                name: self.get_metric_stats(name)
                for name in self.metrics.keys()
            }
        }


class EventTracker:
    """Отслеживание событий в системе."""

    def __init__(self):
        self.events: List[Dict[str, Any]] = []

    def track_event(self, event_type: str, user_id: Optional[str] = None,
                   data: Optional[Dict] = None):
        """Записать событие."""
        event = {
            'timestamp': datetime.now().isoformat(),
            'type': event_type,
            'user_id': user_id,
            'data': data or {},
        }
        self.events.append(event)

    def get_events_by_type(self, event_type: str, limit: int = 100) -> List[Dict]:
        """Получить события по типу."""
        return [e for e in self.events if e['type'] == event_type][:limit]

    def get_user_events(self, user_id: str, limit: int = 100) -> List[Dict]:
        """Получить события пользователя."""
        return [e for e in self.events if e['user_id'] == user_id][:limit]


class PerformanceMonitor:
    """Мониторинг производительности."""

    def __init__(self):
        self.timings: Dict[str, List[float]] = defaultdict(list)

    def record_timing(self, operation: str, duration_ms: float):
        """Записать время операции."""
        self.timings[operation].append(duration_ms)

    def get_performance_report(self) -> Dict[str, Dict]:
        """Получить отчёт производительности."""
        report = {}
        for operation, timings in self.timings.items():
            if timings:
                report[operation] = {
                    'count': len(timings),
                    'min_ms': min(timings),
                    'max_ms': max(timings),
                    'avg_ms': sum(timings) / len(timings),
                }
        return report


# Глобальные экземпляры
metrics_collector = MetricsCollector()
event_tracker = EventTracker()
performance_monitor = PerformanceMonitor()


def get_analytics_summary() -> Dict[str, Any]:
    """Получить сводку по аналитике."""
    return {
        'timestamp': datetime.now().isoformat(),
        'metrics_count': sum(len(v) for v in metrics_collector.metrics.values()),
        'events_count': len(event_tracker.events),
        'performance_ops': len(performance_monitor.timings),
        'metrics_stats': metrics_collector.export_metrics(),
        'performance': performance_monitor.get_performance_report(),
    }
