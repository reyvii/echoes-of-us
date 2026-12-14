"""
Analytics Charts Module
Разработка модуля визуализации данных аналитики.
"""

import json
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import statistics


class ChartBuilder:
    """Построитель графиков для аналитики."""

    def __init__(self, title: str, chart_type: str):
        self.title = title
        self.chart_type = chart_type  # 'line', 'bar', 'pie', 'scatter'
        self.data_points: List[Dict[str, Any]] = []
        self.labels: List[str] = []

    def add_data_point(self, label: str, value: float, metadata: Optional[Dict] = None):
        """Добавить точку данных на график."""
        self.labels.append(label)
        self.data_points.append({
            'label': label,
            'value': value,
            'metadata': metadata or {},
        })

    def add_multiple_points(self, data: List[Tuple[str, float]]):
        """Добавить несколько точек."""
        for label, value in data:
            self.add_data_point(label, value)

    def get_chart_config(self) -> Dict[str, Any]:
        """Получить конфиг графика для frontend."""
        return {
            'type': self.chart_type,
            'title': self.title,
            'labels': self.labels,
            'datasets': [{
                'label': self.title,
                'data': [p['value'] for p in self.data_points],
                'backgroundColor': self._get_colors(len(self.data_points)),
            }],
        }

    def get_summary_stats(self) -> Dict[str, float]:
        """Получить статистику по данным."""
        values = [p['value'] for p in self.data_points]
        if not values:
            return {}

        return {
            'count': len(values),
            'min': min(values),
            'max': max(values),
            'mean': statistics.mean(values),
            'median': statistics.median(values),
            'sum': sum(values),
        }

    @staticmethod
    def _get_colors(count: int) -> List[str]:
        """Генерировать цвета для графика."""
        colors = [
            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
            '#9966FF', '#FF9F40', '#FF6384', '#C9CBCF',
        ]
        return (colors * ((count // len(colors)) + 1))[:count]

    def to_json(self) -> str:
        """Экспортировать в JSON."""
        return json.dumps({
            'title': self.title,
            'type': self.chart_type,
            'config': self.get_chart_config(),
            'stats': self.get_summary_stats(),
            'created_at': datetime.now().isoformat(),
        }, indent=2)


class TimeSeriesChart(ChartBuilder):
    """График временного ряда."""

    def __init__(self, title: str):
        super().__init__(title, 'line')
        self.timestamps: List[str] = []

    def add_time_point(self, timestamp: str, value: float, metadata: Optional[Dict] = None):
        """Добавить точку временного ряда."""
        self.timestamps.append(timestamp)
        self.add_data_point(timestamp, value, metadata)

    def get_chart_config(self) -> Dict[str, Any]:
        """Переопределить конфиг для временного ряда."""
        base_config = super().get_chart_config()
        base_config['options'] = {
            'responsive': True,
            'scales': {
                'x': {'type': 'time'},
                'y': {'type': 'linear'},
            }
        }
        return base_config


class CategoryChart(ChartBuilder):
    """График по категориям."""

    def __init__(self, title: str, chart_type: str = 'bar'):
        super().__init__(title, chart_type)

    def get_chart_config(self) -> Dict[str, Any]:
        """Переопределить конфиг для категорий."""
        base_config = super().get_chart_config()
        if self.chart_type == 'bar':
            base_config['options'] = {
                'responsive': True,
                'scales': {
                    'y': {'beginAtZero': True}
                }
            }
        return base_config


class DashboardComposer:
    """Композитор панели управления."""

    def __init__(self, title: str):
        self.title = title
        self.charts: List[ChartBuilder] = []
        self.created_at = datetime.now().isoformat()

    def add_chart(self, chart: ChartBuilder):
        """Добавить график на панель."""
        self.charts.append(chart)

    def get_dashboard_config(self) -> Dict[str, Any]:
        """Получить конфиг всей панели."""
        return {
            'title': self.title,
            'created_at': self.created_at,
            'charts': [
                {
                    'config': chart.get_chart_config(),
                    'stats': chart.get_summary_stats(),
                }
                for chart in self.charts
            ],
            'total_charts': len(self.charts),
        }

    def export_html(self) -> str:
        """Экспортировать в HTML для быстрого просмотра."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{self.title}</title>
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .chart-container {{ max-width: 800px; margin: 20px 0; }}
                h1 {{ color: #333; }}
            </style>
        </head>
        <body>
            <h1>{self.title}</h1>
            <p>Created: {self.created_at}</p>
        """

        for i, chart in enumerate(self.charts):
            html += f"""
            <div class="chart-container">
                <canvas id="chart-{i}"></canvas>
            </div>
            <script>
                const ctx = document.getElementById('chart-{i}').getContext('2d');
                const config = {json.dumps(chart.get_chart_config())};
                new Chart(ctx, config);
            </script>
            """

        html += """
        </body>
        </html>
        """
        return html


class AnalyticsRenderer:
    """Рендер данных аналитики в различные форматы."""

    @staticmethod
    def render_text_report(charts: List[ChartBuilder]) -> str:
        """Рендер в текстовый отчёт."""
        lines = [
            "=" * 60,
            "ANALYTICS REPORT",
            "=" * 60,
            "",
        ]

        for chart in charts:
            lines.append(f"Chart: {chart.title}")
            lines.append(f"Type: {chart.chart_type}")
            stats = chart.get_summary_stats()
            for key, value in stats.items():
                lines.append(f"  {key}: {value:.2f}" if isinstance(value, float) else f"  {key}: {value}")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def render_csv_report(chart: ChartBuilder) -> str:
        """Рендер графика в CSV."""
        lines = [
            "label,value",
        ]
        for point in chart.data_points:
            lines.append(f'{point["label"]},{point["value"]}')
        return "\n".join(lines)
