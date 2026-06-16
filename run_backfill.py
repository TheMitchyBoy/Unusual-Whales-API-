#!/usr/bin/env python3
"""Run all Unusual Whales backfills (flow alerts + periscope)."""

from fetch_flow_alerts import fetch_and_store as fetch_flow_alerts
from fetch_periscope import fetch_and_store as fetch_periscope


if __name__ == "__main__":
    fetch_flow_alerts()
    fetch_periscope()
