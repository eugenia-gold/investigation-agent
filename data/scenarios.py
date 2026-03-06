"""Simulated observability data for DB pool exhaustion investigation scenario."""

SCENARIOS = {
    "checkout-service": {
        "health": {
            "status": "degraded",
            "p50_ms": 420,
            "p99_ms": 2400,
            "error_rate": 0.042,
            "uptime": "99.1%",
            "last_deploy": "2h ago — v2.14.3",
            "active_alerts": ["high_latency", "elevated_error_rate"],
        },
        "logs": {
            "default": [
                {
                    "ts": "14:02:11",
                    "severity": "ERROR",
                    "msg": "DB connection timeout after 5000ms",
                    "trace_id": "abc121",
                    "metadata": {"host": "checkout-pod-1", "db": "orders"},
                },
                {
                    "ts": "14:02:18",
                    "severity": "ERROR",
                    "msg": "DB connection timeout after 5000ms",
                    "trace_id": "abc122",
                    "metadata": {"host": "checkout-pod-2", "db": "orders"},
                },
                {
                    "ts": "14:02:31",
                    "severity": "ERROR",
                    "msg": "Circuit breaker OPEN for db-pool",
                    "trace_id": "abc123",
                    "metadata": {"pool": "db-pool", "state": "OPEN"},
                },
                {
                    "ts": "14:02:45",
                    "severity": "WARN",
                    "msg": "Retrying DB connection (attempt 3/3)",
                    "trace_id": "abc124",
                },
                {
                    "ts": "14:03:02",
                    "severity": "ERROR",
                    "msg": "Request failed: upstream DB unavailable",
                    "trace_id": "abc125",
                },
            ]
        },
        "metrics": {
            "db_connections": {
                "datapoints": [
                    {"ts": "13:02", "value": 80},
                    {"ts": "13:22", "value": 120},
                    {"ts": "13:42", "value": 145},
                    {"ts": "14:02", "value": 150},
                ],
                "current": 150,
                "threshold": 100,
                "is_breaching": True,
            },
            "request_latency_p99": {
                "datapoints": [
                    {"ts": "13:02", "value": 180},
                    {"ts": "13:22", "value": 650},
                    {"ts": "13:42", "value": 1800},
                    {"ts": "14:02", "value": 2400},
                ],
                "current": 2400,
                "threshold": 500,
                "is_breaching": True,
            },
        },
        "deployments": [
            {
                "version": "v2.14.3",
                "deployed_by": "ci-pipeline",
                "deployed_at": "2h ago",
                "change_summary": "Add batch order processing: increased DB connection pool usage for bulk queries",
            }
        ],
        "alerts": [
            {
                "name": "checkout_high_latency",
                "severity": "critical",
                "status": "firing",
                "started_at": "13:58",
                "message": "p99 latency 2400ms exceeds threshold 500ms",
            },
            {
                "name": "checkout_error_rate",
                "severity": "warning",
                "status": "firing",
                "started_at": "14:01",
                "message": "Error rate 4.2% exceeds threshold 1%",
            },
        ],
    },
    "database-primary": {
        "health": {
            "status": "degraded",
            "p50_ms": 180,
            "p99_ms": 950,
            "error_rate": 0.008,
            "uptime": "99.8%",
            "last_deploy": "3 days ago — v1.9.1",
            "active_alerts": ["db_connection_pool_exhausted"],
        },
        "logs": {
            "default": [
                {
                    "ts": "14:01:55",
                    "severity": "ERROR",
                    "msg": "Max connection pool size reached (150/150)",
                    "trace_id": "db101",
                },
                {
                    "ts": "14:02:03",
                    "severity": "WARN",
                    "msg": "Connection queue depth: 47 waiting",
                    "trace_id": "db102",
                },
                {
                    "ts": "14:02:19",
                    "severity": "WARN",
                    "msg": "Slow query detected: 8200ms for batch_order_insert",
                    "trace_id": "db103",
                    "metadata": {"query": "batch_order_insert", "duration_ms": 8200},
                },
                {
                    "ts": "14:03:08",
                    "severity": "ERROR",
                    "msg": "Connection refused: pool exhausted",
                    "trace_id": "db104",
                },
            ]
        },
        "metrics": {
            "connection_pool_usage": {
                "datapoints": [
                    {"ts": "13:02", "value": 80},
                    {"ts": "13:22", "value": 120},
                    {"ts": "13:42", "value": 145},
                    {"ts": "14:02", "value": 150},
                ],
                "current": 150,
                "threshold": 150,
                "is_breaching": True,
            },
            "query_duration_p99": {
                "datapoints": [
                    {"ts": "13:02", "value": 120},
                    {"ts": "13:22", "value": 340},
                    {"ts": "13:42", "value": 1800},
                    {"ts": "14:02", "value": 8200},
                ],
                "current": 8200,
                "threshold": 1000,
                "is_breaching": True,
            },
        },
        "deployments": [],
        "alerts": [
            {
                "name": "db_connection_pool_exhausted",
                "severity": "critical",
                "status": "firing",
                "started_at": "13:58",
                "message": "Connection pool at 100% capacity (150/150). New connections are being refused.",
            }
        ],
    },
    "api-gateway": {
        "health": {
            "status": "healthy",
            "p50_ms": 12,
            "p99_ms": 45,
            "error_rate": 0.001,
            "uptime": "99.99%",
            "last_deploy": "5 days ago — v3.2.0",
            "active_alerts": [],
        },
        "logs": {
            "default": [
                {
                    "ts": "14:02:00",
                    "severity": "INFO",
                    "msg": "Routed POST /api/orders to checkout-service",
                    "trace_id": "gw201",
                },
                {
                    "ts": "14:02:15",
                    "severity": "INFO",
                    "msg": "Routed GET /api/products to product-service",
                    "trace_id": "gw202",
                },
                {
                    "ts": "14:02:47",
                    "severity": "INFO",
                    "msg": "Health check passed for all upstream targets",
                    "trace_id": "gw203",
                },
            ]
        },
        "metrics": {
            "request_latency_p99": {
                "datapoints": [
                    {"ts": "13:02", "value": 40},
                    {"ts": "13:22", "value": 42},
                    {"ts": "13:42", "value": 44},
                    {"ts": "14:02", "value": 45},
                ],
                "current": 45,
                "threshold": 200,
                "is_breaching": False,
            },
            "error_rate": {
                "datapoints": [
                    {"ts": "13:02", "value": 0.001},
                    {"ts": "13:22", "value": 0.001},
                    {"ts": "13:42", "value": 0.001},
                    {"ts": "14:02", "value": 0.001},
                ],
                "current": 0.001,
                "threshold": 0.01,
                "is_breaching": False,
            },
        },
        "deployments": [
            {
                "version": "v3.2.0",
                "deployed_by": "ci-pipeline",
                "deployed_at": "5 days ago",
                "change_summary": "Routine update: TLS cert rotation and minor dependency bumps",
            }
        ],
        "alerts": [],
    },
}
