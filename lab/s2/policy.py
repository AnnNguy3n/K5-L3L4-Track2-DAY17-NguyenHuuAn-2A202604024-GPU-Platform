"""Section 2 · autoscaling policies.  YOU EDIT THIS FILE (policy_queue).

A policy is called every DECIDE_EVERY seconds with an observation and a dict it may use
as memory. It returns the number of workers it wants (the controller clamps to [MIN, MAX]).

    Obs fields:
      t            seconds since start
      waiting      tasks in the queue, not started
      running      tasks being served right now
      ready        workers that finished cold start and take work
      starting     workers still in cold start (they cost money, serve nothing)
      cpu          mean CPU utilisation of ready workers, 0..1
      cold_s       cold start of one worker, seconds (from your Section 1 result)
      capacity     tasks/s one ready worker can serve
"""
from __future__ import annotations

import math
from dataclasses import dataclass

MIN_WORKERS, MAX_WORKERS = 1, 16
DECIDE_EVERY = 5


@dataclass
class Obs:
    t: float
    waiting: int
    running: int
    ready: int
    starting: int
    cpu: float
    cold_s: float
    capacity: float


def policy_cpu(obs: Obs, mem: dict) -> int:
    """Baseline, shaped like the Kubernetes HPA: desired = ceil(current * metric / target),
    tolerance 10 %, scale-down only after the recommendation has stayed lower for 30 s."""
    target, tol, window = 0.60, 0.10, 30
    current = obs.ready + obs.starting
    ratio = obs.cpu / target
    desired = current if abs(ratio - 1) <= tol else math.ceil(current * ratio)
    hist = mem.setdefault("recs", [])
    hist.append((obs.t, desired))
    mem["recs"] = hist = [(t, d) for t, d in hist if obs.t - t <= window]
    if desired < current:
        desired = max(d for _, d in hist)
    return desired


def policy_queue(obs: Obs, mem: dict) -> int:
    """Scale on the estimated backlog when newly requested workers become ready."""
    current = obs.ready + obs.starting
    previous_waiting = mem.get("waiting", 0)
    previous_ready = mem.get("ready", obs.ready)
    mem["waiting"] = obs.waiting
    mem["ready"] = obs.ready

    if not obs.waiting:
        idle_since = mem.setdefault("idle_since", obs.t)
        if obs.t - idle_since >= max(2 * DECIDE_EVERY, obs.cold_s):
            return max(MIN_WORKERS, current - 1)
        return current

    mem.pop("idle_since", None)
    # With queued work, estimate arrivals from recent service and backlog growth.
    queue_growth = (obs.waiting - previous_waiting) / DECIDE_EVERY
    recent_capacity = (previous_ready + obs.ready) / 2 * obs.capacity
    arrival_rate = max(0.0, recent_capacity + queue_growth)
    ready_capacity = obs.ready * obs.capacity
    backlog_at_ready = obs.waiting + (arrival_rate - ready_capacity) * obs.cold_s
    if backlog_at_ready <= 0:
        return current

    drain_window = max(DECIDE_EVERY, obs.cold_s)
    desired = math.ceil((arrival_rate + backlog_at_ready / drain_window) / obs.capacity)
    # Starting workers count toward the target even though they cannot serve yet.
    return max(current, min(MAX_WORKERS, desired))


POLICIES = {"cpu": policy_cpu, "queue": policy_queue}
