#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-only

import os
import time


def android_elapsed_realtime_ms():
    """Returns Android SystemClock.elapsedRealtime() in ms, or None off-Android."""
    try:
        from jnius import autoclass

        SystemClock = autoclass("android.os.SystemClock")
        return int(SystemClock.elapsedRealtime())
    except Exception:
        return None


def collect_integrity_signals():
    """Collects non-blocking Android environment integrity signals via pyjnius."""
    signals = {
        "platform": "non_android",
        "test_keys": None,
        "su_binary_found": None,
        "debugger_connected": None,
        "mock_location_enabled": None,
        "external_camera_detected": None,
        "camera_count": None,
        "integrity_warnings": [],
    }

    try:
        from jnius import autoclass

        Build = autoclass("android.os.Build")
        Debug = autoclass("android.os.Debug")
        SettingsSecure = autoclass("android.provider.Settings$Secure")
        Context = autoclass("android.content.Context")
        CameraCharacteristics = autoclass("android.hardware.camera2.CameraCharacteristics")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")

        signals["platform"] = "android"
        activity = PythonActivity.mActivity

        # 1. Vérification des clés de signature système (ROM non officielle / root fréquent)
        tags = str(Build.TAGS or "")
        is_test_keys = "test-keys" in tags
        signals["test_keys"] = is_test_keys
        if is_test_keys:
            signals["integrity_warnings"].append("build_test_keys")

        # 2. Recherche des binaires su / Magisk courants
        su_paths = (
            "/system/bin/su",
            "/system/xbin/su",
            "/sbin/su",
            "/system/app/Superuser.apk",
            "/data/local/xbin/su",
            "/data/local/bin/su",
            "/system/sd/xbin/su",
            "/sbin/.magisk",
        )
        su_found = any(os.path.exists(p) for p in su_paths)
        signals["su_binary_found"] = su_found
        if su_found:
            signals["integrity_warnings"].append("su_binary_present")

        # 3. Vérification d'un débogueur actif (Frida / ADB / Android Studio)
        dbg = bool(Debug.isDebuggerConnected())
        signals["debugger_connected"] = dbg
        if dbg:
            signals["integrity_warnings"].append("debugger_connected")

        # 4. Vérification de la localisation fictive (Mock Location - Android < 6.0 / paramètre système)
        if activity is not None:
            resolver = activity.getContentResolver()
            mock_setting = SettingsSecure.getString(resolver, "mock_location")
            mock_enabled = str(mock_setting) == "1"
            signals["mock_location_enabled"] = mock_enabled
            if mock_enabled:
                signals["integrity_warnings"].append("mock_location_setting_enabled")

            # 5. Vérification des caméras physiques vs externes/virtuelles (Camera2)
            cam_manager = activity.getSystemService(Context.CAMERA_SERVICE)
            if cam_manager is not None:
                cam_ids = cam_manager.getCameraIdList()
                signals["camera_count"] = len(cam_ids)
                external_found = False
                # LENS_FACING_EXTERNAL = 2 dans l'API Android Camera2
                lens_facing_external = getattr(CameraCharacteristics, "LENS_FACING_EXTERNAL", 2)
                for cid in cam_ids:
                    chars = cam_manager.getCameraCharacteristics(cid)
                    facing = chars.get(CameraCharacteristics.LENS_FACING)
                    if facing is not None and int(facing) == int(lens_facing_external):
                        external_found = True
                signals["external_camera_detected"] = external_found
                if external_found:
                    signals["integrity_warnings"].append("external_or_virtual_camera_present")

    except Exception:
        # Hors Android ou accès restreint : ne jamais bloquer la capture sur le terrain
        pass

    return signals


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

        integrity = collect_integrity_signals()
        warnings_str = ",".join(integrity["integrity_warnings"]) if integrity["integrity_warnings"] else "none"

        block = (
            "\n\n--- FIELD_SIGNALS (untrusted device telemetry) ---\n"
            f"elapsed_realtime_start_ms: {self.capture_started_ms}\n"
            f"elapsed_realtime_end_ms: {ended_ms}\n"
            f"capture_to_seal_ms: {duration_ms}\n"
            f"aborted_captures_since_last_seal: {self.aborted_captures}\n"
            f"location_provider: {location_provider}\n"
            f"platform: {integrity['platform']}\n"
            f"test_keys: {integrity['test_keys']}\n"
            f"su_binary_found: {integrity['su_binary_found']}\n"
            f"debugger_connected: {integrity['debugger_connected']}\n"
            f"mock_location_enabled: {integrity['mock_location_enabled']}\n"
            f"external_camera_detected: {integrity['external_camera_detected']}\n"
            f"camera_count: {integrity['camera_count']}\n"
            f"integrity_warnings: {warnings_str}\n"
        )
        self.aborted_captures = 0
        self.capture_started_ms = None
        self.capture_started_mono_ns = None
        return base_note + block
                
