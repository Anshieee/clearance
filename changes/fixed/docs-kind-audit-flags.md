- Collector runbook: the settings for a new kind cluster now also work with Kubernetes 1.35 and older. Before, kind ignored them without a
  message there, so the API server sent no audit events.
