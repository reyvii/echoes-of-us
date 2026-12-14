"""
Sample Data Module
Примеры данных для демонстрации работы аналитики.
"""

import json
from datetime import datetime, timedelta
from typing import List, Dict, Any


SAMPLE_METRICS = {
    "user_signups": [
        {"timestamp": (datetime.now() - timedelta(hours=24)).isoformat(), "value": 42},
        {"timestamp": (datetime.now() - timedelta(hours=20)).isoformat(), "value": 38},
        {"timestamp": (datetime.now() - timedelta(hours=16)).isoformat(), "value": 51},
        {"timestamp": (datetime.now() - timedelta(hours=12)).isoformat(), "value": 45},
        {"timestamp": (datetime.now() - timedelta(hours=8)).isoformat(), "value": 58},
        {"timestamp": (datetime.now() - timedelta(hours=4)).isoformat(), "value": 62},
        {"timestamp": datetime.now().isoformat(), "value": 55},
    ],
    "page_views": [
        {"timestamp": (datetime.now() - timedelta(hours=24)).isoformat(), "value": 1240},
        {"timestamp": (datetime.now() - timedelta(hours=20)).isoformat(), "value": 1320},
        {"timestamp": (datetime.now() - timedelta(hours=16)).isoformat(), "value": 1450},
        {"timestamp": (datetime.now() - timedelta(hours=12)).isoformat(), "value": 1680},
        {"timestamp": (datetime.now() - timedelta(hours=8)).isoformat(), "value": 1890},
        {"timestamp": (datetime.now() - timedelta(hours=4)).isoformat(), "value": 2100},
        {"timestamp": datetime.now().isoformat(), "value": 1950},
    ],
    "conversion_rate": [
        {"timestamp": (datetime.now() - timedelta(hours=24)).isoformat(), "value": 3.2},
        {"timestamp": (datetime.now() - timedelta(hours=20)).isoformat(), "value": 3.5},
        {"timestamp": (datetime.now() - timedelta(hours=16)).isoformat(), "value": 3.1},
        {"timestamp": (datetime.now() - timedelta(hours=12)).isoformat(), "value": 3.8},
        {"timestamp": (datetime.now() - timedelta(hours=8)).isoformat(), "value": 4.1},
        {"timestamp": (datetime.now() - timedelta(hours=4)).isoformat(), "value": 3.9},
        {"timestamp": datetime.now().isoformat(), "value": 4.3},
    ],
}

SAMPLE_EVENTS = [
    {
        "timestamp": (datetime.now() - timedelta(minutes=30)).isoformat(),
        "type": "user_login",
        "user_id": "user_001",
        "data": {"device": "desktop", "browser": "Chrome"},
    },
    {
        "timestamp": (datetime.now() - timedelta(minutes=25)).isoformat(),
        "type": "page_view",
        "user_id": "user_001",
        "data": {"page": "/dashboard", "time_spent": 120},
    },
    {
        "timestamp": (datetime.now() - timedelta(minutes=20)).isoformat(),
        "type": "button_click",
        "user_id": "user_001",
        "data": {"button_id": "btn_export", "action": "export_data"},
    },
    {
        "timestamp": (datetime.now() - timedelta(minutes=15)).isoformat(),
        "type": "user_logout",
        "user_id": "user_001",
        "data": {"session_duration": 450},
    },
    {
        "timestamp": (datetime.now() - timedelta(minutes=10)).isoformat(),
        "type": "user_login",
        "user_id": "user_002",
        "data": {"device": "mobile", "browser": "Safari"},
    },
]

SAMPLE_PERFORMANCE = {
    "api_response_time": [
        {"endpoint": "/api/users", "time_ms": 145},
        {"endpoint": "/api/metrics", "time_ms": 320},
        {"endpoint": "/api/charts", "time_ms": 280},
        {"endpoint": "/api/export", "time_ms": 450},
    ],
    "database_queries": [
        {"query": "SELECT * FROM users", "time_ms": 85},
        {"query": "SELECT * FROM events", "time_ms": 120},
        {"query": "SELECT * FROM metrics", "time_ms": 95},
    ],
}

SAMPLE_CATEGORIES = {
    "device_types": [
        {"category": "Desktop", "value": 65},
        {"category": "Mobile", "value": 30},
        {"category": "Tablet", "value": 5},
    ],
    "browser_types": [
        {"category": "Chrome", "value": 55},
        {"category": "Firefox", "value": 20},
        {"category": "Safari", "value": 15},
        {"category": "Edge", "value": 10},
    ],
    "user_regions": [
        {"category": "Europe", "value": 40},
        {"category": "Asia", "value": 35},
        {"category": "North America", "value": 20},
        {"category": "Other", "value": 5},
    ],
}


def get_sample_metrics(metric_name: str = None) -> Dict[str, Any]:
    """Получить примеры метрик."""
    if metric_name:
        return {metric_name: SAMPLE_METRICS.get(metric_name, [])}
    return SAMPLE_METRICS


def get_sample_events(limit: int = 100) -> List[Dict[str, Any]]:
    """Получить примеры событий."""
    return SAMPLE_EVENTS[:limit]


def get_sample_performance() -> Dict[str, List[Dict]]:
    """Получить примеры данных производительности."""
    return SAMPLE_PERFORMANCE


def get_sample_categories(category_name: str = None) -> Dict[str, List[Dict]]:
    """Получить примеры категоризированных данных."""
    if category_name:
        return {category_name: SAMPLE_CATEGORIES.get(category_name, [])}
    return SAMPLE_CATEGORIES


def export_all_samples() -> str:
    """Экспортировать все примеры в JSON."""
    data = {
        "exported_at": datetime.now().isoformat(),
        "metrics": SAMPLE_METRICS,
        "events": SAMPLE_EVENTS,
        "performance": SAMPLE_PERFORMANCE,
        "categories": SAMPLE_CATEGORIES,
    }
    return json.dumps(data, indent=2)
