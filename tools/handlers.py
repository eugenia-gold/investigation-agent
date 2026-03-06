"""Tool handler functions and dispatcher registry for the five observability tools."""

from data.scenarios import SCENARIOS


def _unknown(service_name: str) -> dict:
    return {
        "error": f"Service '{service_name}' not found",
        "available_services": list(SCENARIOS.keys()),
    }


def check_service_health(service_name: str) -> dict:
    if service_name not in SCENARIOS:
        return _unknown(service_name)
    return SCENARIOS[service_name]["health"]


def query_logs(service_name: str, severity: str = None, time_range: str = None) -> dict:
    if service_name not in SCENARIOS:
        return _unknown(service_name)
    return {"service": service_name, "entries": SCENARIOS[service_name]["logs"]["default"]}


def get_metrics(service_name: str, metric_name: str, time_range: str = None) -> dict:
    if service_name not in SCENARIOS:
        return _unknown(service_name)
    metric = SCENARIOS[service_name]["metrics"].get(metric_name)
    if metric is None:
        return {
            "error": f"Metric '{metric_name}' not found for {service_name}",
            "available_metrics": list(SCENARIOS[service_name]["metrics"].keys()),
        }
    return metric


def list_recent_deployments(service_name: str, time_range: str = None) -> dict:
    if service_name not in SCENARIOS:
        return _unknown(service_name)
    return {"service": service_name, "deployments": SCENARIOS[service_name]["deployments"]}


def get_related_alerts(service_name: str, status: str = None) -> dict:
    if service_name not in SCENARIOS:
        return _unknown(service_name)
    return {"service": service_name, "alerts": SCENARIOS[service_name]["alerts"]}


DISPATCHER = {
    "check_service_health": check_service_health,
    "query_logs": query_logs,
    "get_metrics": get_metrics,
    "list_recent_deployments": list_recent_deployments,
    "get_related_alerts": get_related_alerts,
}
