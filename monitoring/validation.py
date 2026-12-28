from __future__ import annotations

from .models import MonitorConfig, TargetConfig
from .probes.probe_common import ping_time_limit
from .probes.traceroute import traceroute_time_limit

# limit max hops to a reasonable number for schedule validation, even if the probe config allows more
MAX_VALIDATION_HOPS = 20


def estimated_target_duration(target: TargetConfig) -> float:
    """Return a conservative upper bound for one target execution."""
    if target.probe is None:
        return 0
    probe = target.probe
    timeout = target.timeout_seconds
    if probe.type in {"traceroute_icmp", "traceroute_tcp"}:
        # cap max_hops to a reasonable number for schedule validation.
        measured_hops = max(
            min(probe.max_hops, MAX_VALIDATION_HOPS) - probe.first_ttl + 1,
            0,
        )
        return traceroute_time_limit(target, measured_hops)
    if probe.type in {"icmp_ping", "tcp_ping"}:
        return ping_time_limit(
            timeout, target.count, target.minimum_delay_per_ping_seconds
        )
    total_attempts = target.count
    # Delay is included in the timeout budget unless the configured delay is longer.
    inter_attempt_time = max(0, total_attempts - 1) * max(
        timeout, target.minimum_delay_per_ping_seconds
    )
    return timeout + inter_attempt_time


def validate_schedule(config: MonitorConfig) -> list[str]:
    interval = config.scheduler.interval_seconds
    messages: list[str] = []
    for target in config.targets:
        duration = estimated_target_duration(target)
        difference = duration - interval
        if difference > 0:
            messages.append(
                f"target {target.name!r} can take up to {duration:.1f}s, "
                f"exceeding the global interval by {difference:.1f}s"
            )
        else:
            messages.append(
                f"target {target.name!r}: estimated maximum {duration:.1f}s "
                f"within the global interval ({interval:.1f}s)"
            )
    return messages


def estimated_cycle_duration(config: MonitorConfig) -> float:
    """Return the total time to execute all targets sequentially, including minimum delays."""
    total = sum(estimated_target_duration(target) for target in config.targets)
    # Aggiungi i ritardi minimi tra un target e l'altro (N-1 ritardi per N target)
    n_targets = len(config.targets)
    if n_targets > 1:
        total += (
            n_targets - 1
        ) * config.scheduler.minimum_delay_between_targets_seconds
    return total


def validate_full_cycle(config: MonitorConfig) -> list[str]:
    """
    Validate che l'intero ciclo di tutti i target rientri nell'intervallo configurato.
    Restituisce (durata_totale_ciclo, lista_messaggi).
    """
    cycle_duration = estimated_cycle_duration(config)
    interval = config.scheduler.interval_seconds
    messages: list[str] = []

    # Messaggio sul ciclo complessivo
    if cycle_duration > interval:
        messages.append(
            f"{cycle_duration:.1f}s total for {len(config.targets)} targets, "
            f"exceeding the configured interval ({interval:.1f}s) by {cycle_duration - interval:.1f}s"
        )
    else:
        messages.append(
            f"{cycle_duration:.1f}s total for {len(config.targets)} targets, "
            f"within the configured interval ({interval:.1f}s)"
        )

    return messages
