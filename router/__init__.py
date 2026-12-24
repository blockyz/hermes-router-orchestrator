"""Routing Core package.

Provides the Router (route selection), Scheduler (task scheduling, reservations,
and quota management), Registry (model catalog), and Grants (authorization).

This package is isolated from the Orchestration Core. The Scheduler is the
sole route-selection authority; it does not duplicate or bypass orchestration
lifecycle logic.
"""
