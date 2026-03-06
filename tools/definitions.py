"""Claude API tool schemas for the five observability tools."""

TOOL_DEFINITIONS = [
    {
        "name": "check_service_health",
        "description": (
            "Returns current health snapshot of a service: HTTP status code, p50 and p99 "
            "request latency in milliseconds, error rate as a decimal, uptime percentage, "
            "last deployment version and time, and list of active alert names. "
            "Use when you need to assess whether a service is currently degraded."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "Service identifier, e.g. 'checkout-service'",
                },
            },
            "required": ["service_name"],
        },
    },
    {
        "name": "query_logs",
        "description": (
            "Returns recent log entries for a service. Each entry includes timestamp, "
            "severity (INFO/WARN/ERROR), message text, and trace ID. "
            "Use when you need to understand error patterns or correlate log messages with anomalies."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "Service identifier, e.g. 'checkout-service'",
                },
                "severity": {
                    "type": "string",
                    "description": "Filter by log level, e.g. 'ERROR', 'WARN', 'INFO'",
                },
                "time_range": {
                    "type": "string",
                    "description": "Time window to query, e.g. '1h', '30m'",
                },
            },
            "required": ["service_name"],
        },
    },
    {
        "name": "get_metrics",
        "description": (
            "Returns a named metric timeseries for a service: datapoints with timestamp and value, "
            "current value, alerting threshold, and whether the threshold is currently breached. "
            "Use when you need to see trends over time for a specific metric."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "Service identifier, e.g. 'checkout-service'",
                },
                "metric_name": {
                    "type": "string",
                    "description": "Name of the metric to retrieve, e.g. 'db_connections'",
                },
                "time_range": {
                    "type": "string",
                    "description": "Time window to query, e.g. '1h', '30m'",
                },
            },
            "required": ["service_name", "metric_name"],
        },
    },
    {
        "name": "list_recent_deployments",
        "description": (
            "Returns the deployment history for a service: version tag, who deployed, "
            "when, and a change summary. "
            "Use when you need to determine if a recent code change correlates with degraded behavior."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "Service identifier, e.g. 'checkout-service'",
                },
                "time_range": {
                    "type": "string",
                    "description": "Time window to query, e.g. '1h', '30m'",
                },
            },
            "required": ["service_name"],
        },
    },
    {
        "name": "get_related_alerts",
        "description": (
            "Returns alerts associated with a service: alert name, severity, status "
            "(firing or resolved), start time, and message. "
            "Use when you need to see what monitoring rules are currently triggered for a service."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "Service identifier, e.g. 'checkout-service'",
                },
                "status": {
                    "type": "string",
                    "description": "Filter by alert status: 'firing' or 'resolved'",
                },
            },
            "required": ["service_name"],
        },
    },
]
