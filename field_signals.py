#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-only

import time


def android_elapsed_realtime_ms():
    """Returns Android SystemClock.elapsedRealtime() in ms, or None off-Android."""
    try:
        from jnius import autoclass

        SystemClock = autoclass("android.os.SystemClock")
        return int(SystemClock.elapsedRealtime())
    except Exception:
        return None


class FieldFrictionTracker:
    """Tracks lightweight friction signals to raise the cost of staged reports."""

    def __init__(self):
        self.aborted_captures = 0
        self.capture_started_ms = None
        self.capture_started_mono_ns = None

    def mark_capture_start(self):
        self.capture_started_ms = android_elapsed_realtime_ms()
        self.capture_started_mono_ns = time.monotonic_ns()

    def mark_capture_aborted(self):
        self.aborted_captures += 1

    def consume_for_report(self, base_note: str, location_provider: str) -> str:
        ended_ms = android_elapsed_realtime_ms()
        duration_ms = None
        if self.capture_started_ms is not None and ended_ms is not None:
            duration_ms = max(0, ended_ms - self.capture_started_ms)

        block = (
            "\n\n--- FIELD_SIGNALS (untrusted device telemetry) ---\n"
            f"elapsed_realtime_start_ms: {self.capture_started_ms}\n"
            f"elapsed_realtime_end_ms: {ended_ms}\n"
            f"capture_to_seal_ms: {duration_ms}\n"
            f"aborted_captures_since_last_seal: {self.aborted_captures}\n"
            f"location_provider: {location_provider}\n"
        )
        self.aborted_captures = 0
        self.capture_started_ms = None
        self.capture_started_mono_ns = None
        return base_note + block
