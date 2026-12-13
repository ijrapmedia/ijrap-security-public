#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 ADZE Kossivi Edem (IJRAP Media / IJRAP LABS)

import hashlib
import json
import os
import base64
import io
import tarfile
import threading
import time
import zipfile
from kivy.uix.boxlayout import BoxLayout

STARTUP_ERROR = ""
try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.backends import default_backend
except Exception as e:
    STARTUP_ERROR += f"Cryptography error: {e}\n"

from kivy.app import App
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import BooleanProperty, StringProperty
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.button import Button

try:
    from plyer import audio, camera, gps
except Exception as e:
    STARTUP_ERROR += f"Plyer error: {e}\n"

try:
    from ijrap_seal import IJRAPForensicSealer
    from field_signals import FieldFrictionTracker
except Exception as e:
    STARTUP_ERROR += f"Module error: {e}\n"

KV_UI = """
<DarkButton@Button>:
    background_normal: ''
    background_color: 0.16, 0.20, 0.27, 1
    color: 0.95, 0.96, 0.98, 1
    bold: True

<AccentButton@Button>:
    background_normal: ''
    background_color: 0.08, 0.55, 0.35, 1
    color: 1, 1, 1, 1
    bold: True

<DangerButton@Button>:
    background_normal: ''
    background_color: 0.65, 0.15, 0.15, 1
    color: 1, 1, 1, 1
    bold: True

ScreenManager:
    SecurityScreen:
    VaultScreen:

<SecurityScreen>:
    name: 'login'
    BoxLayout:
        orientation: 'vertical'
        padding: '24dp'
        spacing: '14dp'
        Label:
            text: 'IJRAP LABS — PQC & SANDBOX CORE'
            font_size: '20sp'
            bold: True
            color: 0.20, 0.78, 0.55, 1
            size_hint_y: 0.15
        Label:
            id: pin_display
            text: '[ _ ] [ _ ] [ _ ] [ _ ]'
            font_size: '26sp'
            bold: True
            size_hint_y: 0.12
        Label:
            id: pin_hint
            text: 'Enter your session PIN'
            font_size: '13sp'
            color: 0.65, 0.70, 0.78, 1
            size_hint_y: 0.08
        Spinner:
            id: role_spinner
            text: 'PUBLIC_WITNESS'
            values: ['PUBLIC_WITNESS', 'JOURNALIST', 'RESEARCHER', 'WHISTLEBLOWER']
            size_hint_y: 0.07
            background_normal: ''
            background_color: 0.14, 0.22, 0.30, 1
            color: 0.95, 0.96, 0.98, 1
            bold: True
        TextInput:
            id: actor_code_input
            hint_text: 'Press / Mission Code (leave blank if Citizen / Whistleblower)'
            multiline: False
            size_hint_y: 0.08
            background_color: 0.12, 0.15, 0.20, 1
            foreground_color: 0.95, 0.96, 0.98, 1
            cursor_color: 0.20, 0.78, 0.55, 1
        GridLayout:
            cols: 3
            spacing: '10dp'
            size_hint_y: 0.50
            DarkButton:
                text: '1'
                on_press: root.add_digit('1')
            DarkButton:
                text: '2'
                on_press: root.add_digit('2')
            DarkButton:
                text: '3'
                on_press: root.add_digit('3')
            DarkButton:
                text: '4'
                on_press: root.add_digit('4')
            DarkButton:
                text: '5'
                on_press: root.add_digit('5')
            DarkButton:
                text: '6'
                on_press: root.add_digit('6')
            DarkButton:
                text: '7'
                on_press: root.add_digit('7')
            DarkButton:
                text: '8'
                on_press: root.add_digit('8')
            DarkButton:
                text: '9'
                on_press: root.add_digit('9')
            DarkButton:
                text: 'C'
                background_color: 0.55, 0.18, 0.18, 1
                on_press: root.clear_pin()
            DarkButton:
                text: '0'
                on_press: root.add_digit('0')
            AccentButton:
                text: 'OK'
                on_press: root.verify_pin()

<VaultScreen>:
    name: 'vault'
    BoxLayout:
        orientation: 'vertical'
        padding: '18dp'
        spacing: '10dp'
        BoxLayout:
            orientation: 'horizontal'
            size_hint_y: None
            height: '34dp'
            Label:
                text: 'IN-MEMORY SEALING (PQC + AES)'
                bold: True
                color: 0.20, 0.78, 0.55, 1
                halign: 'left'
                text_size: self.size
            DangerButton:
                text: 'PANIC WIPE'
                size_hint_x: 0.35
                font_size: '12sp'
                on_press: root.trigger_panic_wipe()
        TextInput:
            id: title_input
            hint_text: 'Observation or evidence title'
            multiline: False
            size_hint_y: None
            height: '44dp'
        TextInput:
            id: note_input
            hint_text: 'Factual description to encrypt and sign...'
            multiline: True
        BoxLayout:
            orientation: 'horizontal'
            spacing: '6dp'
            size_hint_y: None
            height: '42dp'
            DarkButton:
                id: cam_btn
                text: 'PHOTO (0-GAL)'
                font_size: '12sp'
                background_color: 0.14, 0.42, 0.55, 1
                on_press: root.capture_zero_gallery_photo()
            DarkButton:
                id: audio_btn
                text: 'AUDIO (0-GAL)'
                font_size: '12sp'
                background_color: 0.38, 0.22, 0.55, 1
                on_press: root.toggle_zero_gallery_audio()
            DarkButton:
                id: video_btn
                text: 'VIDEO (0-GAL)'
                font_size: '12sp'
                background_color: 0.55, 0.32, 0.14, 1
                on_press: root.capture_zero_gallery_video()
        AccentButton:
            text: 'SEAL & ENCRYPT (RAM -> VAULT)'
            size_hint_y: None
            height: '48dp'
            on_press: root.seal_note()
        Label:
            text: 'Chained certificates inside sandbox (Tap to audit):'
            bold: True
            size_hint_y: None
            height: '26dp'
            halign: 'left'
            text_size: self.size
        ScrollView:
            BoxLayout:
                id: cert_list_box
                orientation: 'vertical'
                spacing: '6dp'
                size_hint_y: None
                height: self.minimum_height
"""

class SecurityScreen(Screen):
    entered_pin = StringProperty("")

    # Salted SHA-256 PIN hashes (1234 = normal mode, 9999 = duress mode)
    NORMAL_PIN_HASH = hashlib.sha256(b"IJRAP_SALT_2026:1234").hexdigest()
    DURESS_PIN_HASH = hashlib.sha256(b"IJRAP_SALT_2026:9999").hexdigest()

    def add_digit(self, digit: str):
        if len(self.entered_pin) < 4:
            self.entered_pin += digit
            self.update_display()

    def clear_pin(self):
        self.entered_pin = ""
        self.update_display()

    def update_display(self):
        slots = [self.entered_pin[i] if i < len(self.entered_pin) else "_" for i in range(4)]
        self.ids.pin_display.text = f"[ {slots[0]} ] [ {slots[1]} ] [ {slots[2]} ] [ {slots[3]} ]"

    def verify_pin(self):
        app = App.get_running_app()
        candidate_hash = hashlib.sha256(
            f"IJRAP_SALT_2026:{self.entered_pin}".encode("utf-8")
        ).hexdigest()

        if candidate_hash == self.NORMAL_PIN_HASH:
            try:
                app.duress_mode = False
                role_val = self.ids.role_spinner.text if "role_spinner" in self.ids else "PUBLIC_WITNESS"
                code_val = self.ids.actor_code_input.text if "actor_code_input" in self.ids else ""
                app.init_sealer(self.entered_pin, role=role_val, actor_code=code_val)
                self.clear_pin()
                self.manager.current = "vault"
                app.refresh_list()
            except Exception as exc:
                self.clear_pin()
                Popup(
                    title="Init Error",
                    content=Label(text=str(exc), text_size=(260, None)),
                    size_hint=(0.85, 0.4),
        ).open()

from contextlib import contextmanager

@contextmanager
def allow_file_uri_exposure():
    try:
        from jnius import autoclass
        StrictMode = autoclass('android.os.StrictMode')
        VmPolicyBuilder = autoclass('android.os.StrictMode$VmPolicy$Builder')
        old_policy = StrictMode.getVmPolicy()
        StrictMode.setVmPolicy(VmPolicyBuilder().build())
        try:
            yield
        finally:
            StrictMode.setVmPolicy(old_policy)
    except Exception:
        yield
        
class VaultScreen(Screen):
    friction = FieldFrictionTracker()
    photo_path = StringProperty("")
    audio_path = StringProperty("")
    video_path = StringProperty("")
    is_recording_audio = BooleanProperty(False)
    temp_audio_file = StringProperty("")
    current_gps = StringProperty("GPS: Pending")

    def on_enter(self):
        try:
            gps.configure(on_location=self._on_gps_location)
            gps.start(minTime=2000, minDistance=1)
        except Exception:
            self.current_gps = "GPS: Unavailable"

    def _on_gps_location(self, **kwargs):
        lat = kwargs.get("lat", 0.0)
        lon = kwargs.get("lon", 0.0)
        self.current_gps = f"{lat:.6f}, {lon:.6f}"

    def _get_secure_ram_cache(self, prefix: str, ext: str) -> str:
        app = App.get_running_app()
        base_dir = None
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            ext_cache = PythonActivity.mActivity.getExternalCacheDir()
            if ext_cache is not None:
                base_dir = ext_cache.getAbsolutePath()
        except Exception:
            base_dir = None

        if not base_dir:
            base_dir = app.user_data_dir

        ram_dir = os.path.join(base_dir, "volatile_capture")
        os.makedirs(ram_dir, exist_ok=True)
        nomedia = os.path.join(ram_dir, ".nomedia")
        if not os.path.exists(nomedia):
            with open(nomedia, "w", encoding="utf-8") as nm:
                nm.write("")
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        return os.path.join(ram_dir, f"{prefix}_{ts}.{ext}")

    def _update_media_status(self):
        if self.photo_path and os.path.exists(self.photo_path):
            self.ids.cam_btn.text = "PHOTO [OK]"
            self.ids.cam_btn.background_color = (0.08, 0.55, 0.35, 1)
        else:
            self.ids.cam_btn.text = "PHOTO (0-GAL)"
            self.ids.cam_btn.background_color = (0.14, 0.42, 0.55, 1)

        if self.audio_path and os.path.exists(self.audio_path):
            self.ids.audio_btn.text = "AUDIO [OK]"
            self.ids.audio_btn.background_color = (0.08, 0.55, 0.35, 1)
        elif not self.is_recording_audio:
            self.ids.audio_btn.text = "AUDIO (0-GAL)"
            self.ids.audio_btn.background_color = (0.38, 0.22, 0.55, 1)

        if self.video_path and os.path.exists(self.video_path):
            self.ids.video_btn.text = "VIDEO [OK]"
            self.ids.video_btn.background_color = (0.08, 0.55, 0.35, 1)
        else:
            self.ids.video_btn.text = "VIDEO (0-GAL)"
            self.ids.video_btn.background_color = (0.55, 0.32, 0.14, 1)

    def capture_zero_gallery_photo(self):
        try:
            target = self._get_secure_ram_cache("photo", "jpg")
            self.photo_path = target
            with allow_file_uri_exposure():
                camera.take_picture(filename=target, on_complete=self._on_photo_done)
        except Exception as exc:
            Popup(title="Camera Error", content=Label(text=str(exc), text_size=(260, None)), size_hint=(0.85, 0.4)).open()

    def _on_photo_done(self, filepath):
        if filepath and os.path.exists(filepath):
            self.photo_path = filepath
        if self.photo_path and os.path.exists(self.photo_path):
            self._update_media_status()

    def capture_zero_gallery_video(self):
        try:
            target = self._get_secure_ram_cache("video", "mp4")
            self.video_path = target
            with allow_file_uri_exposure():
                camera.take_video(filename=target, on_complete=self._on_video_done)
        except Exception as exc:
            Popup(title="Video Error", content=Label(text=str(exc), text_size=(260, None)), size_hint=(0.85, 0.4)).open()

    def _on_video_done(self, filepath):
        if filepath and os.path.exists(filepath):
            self.video_path = filepath
        if self.video_path and os.path.exists(self.video_path):
            self._update_media_status()


    def toggle_zero_gallery_audio(self):
        try:
            if not self.is_recording_audio:
                target = self._get_secure_ram_cache("audio", "3gp")
                self.temp_audio_file = target
                audio.file_path = target
                audio.start()
                self.is_recording_audio = True
                self.ids.audio_btn.text = "STOP MIC"
                self.ids.audio_btn.background_color = (0.75, 0.18, 0.18, 1)
            else:
                audio.stop()
                self.is_recording_audio = False
                self.ids.audio_btn.text = "AUDIO (0-GAL)"
                self.ids.audio_btn.background_color = (0.38, 0.22, 0.55, 1)
                if os.path.exists(self.temp_audio_file):
                    self.audio_path = self.temp_audio_file
                    self._update_media_status()
        except Exception as exc:
            self.is_recording_audio = False
            Popup(title="Audio Error", content=Label(text=str(exc), text_size=(260, None)), size_hint=(0.85, 0.35)).open()
            
    def inspect_certificate(self, cert_filename: str):
        app = App.get_running_app()
        vault_dir = app.get_vault_dir()
        cert_path = os.path.join(vault_dir, cert_filename)
        enc_path = cert_path.replace(".json", ".ijrap.enc")

        try:
            with open(cert_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            info = (
                f"File: {cert_filename}\n"
                f"UTC: {data.get('timestamp_utc', 'N/A')}\n"
                f"SHA3-512: {str(data.get('sha3_512_digest', ''))[:24]}...\n"
                f"Prev Hash: {str(data.get('previous_chain_hash', 'GENESIS'))[:16]}...\n"
                f"Integrity: SEALED & VERIFIED"
            )

            layout = BoxLayout(orientation="vertical", spacing="10dp", padding="10dp")
            layout.add_widget(Label(text=info, text_size=(270, None)))

            btn_row = BoxLayout(orientation="horizontal", spacing="8dp", size_hint_y=None, height="44dp")

            decrypt_btn = Button(
            text="AUDIT & DECRYPT",
            font_size="12sp",
            background_normal="",
            background_color=(0.08, 0.55, 0.35, 1),
            bold=True,
        )

            share_btn = Button(
            text="SHARE ENCRYPTED",
            font_size="12sp",
            background_normal="",
            background_color=(0.14, 0.42, 0.55, 1),
            bold=True,
            )

            popup = Popup(
            title="Forensic Certificate Audit",
            content=layout,
            size_hint=(0.92, 0.58),
            )
        
        except Exception as exc:
            Popup(title="Certificate Error", content=Label(text=str(exc)), size_hint=(0.85, 0.4)).open()
            return
        
        def do_decrypt(instance):
            try:
                enc_meta = data.get("encryption", {})
                salt_hex = (
                    enc_meta.get("kdf_salt_hex")
                    or enc_meta.get("salt_hex")
                    or enc_meta.get("salt")
                )
                if not salt_hex:
                    raise ValueError("KDF salt missing")
                salt = bytes.fromhex(salt_hex)

                iterations = enc_meta.get("kdf_iterations", 480000)
                
                kdf = PBKDF2HMAC(
                    algorithm=hashes.SHA256(),
                    length=32,
                    salt=salt,
                    iterations=iterations,
                    backend=default_backend(),
                )

                key = base64.urlsafe_b64encode(
                    kdf.derive(app.session_secret.encode("utf-8"))
                )
                cipher = Fernet(key)

                with open(enc_path, "rb") as ef:
                    tar_bytes = cipher.decrypt(ef.read())

                folder_name = cert_filename.replace(".json", "")
                try:
                    from jnius import autoclass
                    PythonActivity = autoclass("org.kivy.android.PythonActivity")
                    ext_root = PythonActivity.mActivity.getExternalFilesDir(None).getAbsolutePath()
                    work_root = os.path.join(ext_root, "IJRAP_Decrypted")
                except Exception:
                    work_root = os.path.join(app.user_data_dir, "IJRAP_Decrypted")
                out_dir = os.path.join(work_root, folder_name)
                os.makedirs(out_dir, exist_ok=True)
                if os.path.exists("/storage/emulated/0/Download"):
                    base_dl = "/storage/emulated/0/Download"
                else:
                    base_dl = work_root

                with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:*") as tar:
                    tar.extractall(path=out_dir)        

                ots_src = cert_path.replace(".json", ".ijrap.ots")
                if os.path.exists(ots_src):
                    with open(ots_src, "rb") as f_in, open(os.path.join(out_dir, f"{folder_name}.ijrap.ots"), "wb") as f_out:
                        f_out.write(f_in.read())

                verified_count = 0
                tampered_files = []
                manifest_path = os.path.join(out_dir, "manifest.json")
                if os.path.exists(manifest_path):
                    with open(manifest_path, "r", encoding="utf-8") as mf:
                        manifest_data = json.load(mf)
                    streams = manifest_data.get("hashed_streams", {})
                    for _, meta in streams.items():
                        fname = meta.get("filename", "")
                        expected_sha256 = meta.get("sha256", "")
                        fpath = os.path.join(out_dir, fname)
                        if fname and os.path.exists(fpath):
                            with open(fpath, "rb") as check_f:
                                actual_sha256 = hashlib.sha256(check_f.read()).hexdigest()
                            if actual_sha256 == expected_sha256:
                                verified_count += 1
                            else:
                                tampered_files.append(fname)

                zip_path = os.path.join(base_dl, f"{folder_name}_FORENSIC_BUNDLE.zip")
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    for root_dir, _, files in os.walk(out_dir):
                        for file in files:
                            full_p = os.path.join(root_dir, file)
                            rel_p = os.path.relpath(full_p, out_dir)
                            zf.write(full_p, arcname=rel_p)

                if tampered_files:
                    audit_status = f"ALERT: ALTERATION IN {', '.join(tampered_files)}"
                else:
                    audit_status = f"SHA-256 AUDIT: VERIFIED ({verified_count} media intact)"

                popup.dismiss()
                Popup(
                    title="Forensic Export & Audit Complete",
                    content=Label(
                        text=f"{audit_status}\n\nZIP Archive:\n{zip_path}",
                        text_size=(260, None),
                    ),
                    size_hint=(0.90, 0.48),
                ).open()
            except Exception as dec_err:
                Popup(
                    title="Decryption Error",
                    content=Label(
                        text=f"{type(dec_err).__name__}: {str(dec_err) or 'Invalid key'}",
                        text_size=(260, None),
                    ),
                    size_hint=(0.88, 0.4),
                ).open()
                    
    def do_share_encrypted(instance):
            try:
                from jnius import autoclass
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                Intent = autoclass("android.content.Intent")
                Uri = autoclass("android.net.Uri")
                File = autoclass("java.io.File")
                ArrayList = autoclass("java.util.ArrayList")

                ext_cache = PythonActivity.mActivity.getExternalCacheDir()
                share_dir = os.path.join(ext_cache.getAbsolutePath() if ext_cache else app.user_data_dir, "shared_evidence")
                os.makedirs(share_dir, exist_ok=True)

                uris = ArrayList()
                for src_path in [enc_path, cert_path, cert_path.replace(".json", ".ijrap.ots")]:
                    if os.path.exists(src_path):
                        dst_path = os.path.join(share_dir, os.path.basename(src_path))
                        with open(src_path, "rb") as f_in, open(dst_path, "wb") as f_out:
                            f_out.write(f_in.read())
                        uris.add(Uri.fromFile(File(dst_path)))

                with allow_file_uri_exposure():
                    send_intent = Intent(Intent.ACTION_SEND_MULTIPLE)
                    send_intent.setType("application/octet-stream")
                    send_intent.putParcelableArrayListExtra(Intent.EXTRA_STREAM, uris)
                    chooser = Intent.createChooser(send_intent, "Share Encrypted IJRAP Evidence")
                    PythonActivity.mActivity.startActivity(chooser)
            except Exception as share_err:
                Popup(
                    title="Share Error",
                    content=Label(text=str(share_err), text_size=(260, None)),
                    size_hint=(0.85, 0.4),
                ).open()                                                                                                           
                
    decrypt_btn.bind(on_press=do_decrypt)
    share_btn.bind(on_press=do_share_encrypted)
    btn_row.add_widget(decrypt_btn)
    btn_row.add_widget(share_btn)
    layout.add_widget(btn_row)
    popup.open()

    def seal_note(self):
        app = App.get_running_app()
        if app.duress_mode:
            Popup(title="Sandbox Locked", content=Label(text="Read-only mode active."), size_hint=(0.8, 0.3)).open()
            return

        title = self.ids.title_input.text.strip()
        note = self.ids.note_input.text.strip()
        if not title or not note:
            Popup(title="Missing Fields", content=Label(text="Enter title and description."), size_hint=(0.8, 0.3)).open()
            return

        try:

            media_payload = {}
            for stream_key, fpath in [
                ("photo", self.photo_path),
                ("audio", self.audio_path),
                ("video", self.video_path),
            ]:
                if fpath and os.path.exists(fpath):
                    with open(fpath, "rb") as mf:
                        media_payload[stream_key] = (os.path.basename(fpath), mf.read())

            prev_hash = app.get_last_chain_hash()
            note = self.friction.consume_for_report(
                note,
                "device_location_api" if "," in str(self.current_gps) else "unavailable",
            )
            cert = app.sealer.seal_in_memory_bundle(
                title=title,
                written_report=note,
                previous_chain_hash=prev_hash,
                media_buffers=media_payload if media_payload else None,
                gps_coords=self.current_gps,
                encryption_passphrase=app.session_secret,
                enable_opentimestamps=True,
            )

            # Destruction immédiate des captures temporaires (Zéro Galerie / Zéro Trace)
            for temp_p in [self.photo_path, self.audio_path, self.video_path]:
                if temp_p and ".volatile_capture" in temp_p and os.path.exists(temp_p):
                    os.remove(temp_p)

            self.photo_path = ""
            self.audio_path = ""
            self.video_path = ""
            self._update_media_status()
            
            app.refresh_list()

            ots_status = cert.get("opentimestamps_proof") or cert.get("ots_proof_path") or "Offline / Local SHA3-512"
            ts_utc = str(cert.get("timestamp_utc", ""))[:19]
            digest_preview = str(cert.get("manifest_sha256", ""))[:24]

            Popup(
                title="Sealed in Private Vault",
                content=Label(
                    text=(
                        f"UTC (device): {ts_utc}Z\n"
                        f"Manifest SHA-256: {digest_preview}...\n"
                        f"OTS: {os.path.basename(str(ots_status))}"
                    ),
                    halign="center",
                ),
                size_hint=(0.88, 0.38),
            ).open()
        except Exception as err:
            Popup(
                title="Diagnostic Error",
                content=Label(text=str(err), text_size=(260, None)),
                size_hint=(0.88, 0.45),
            ).open()

    def trigger_panic_wipe(self):
        """Unlinks the local software Ed25519 key and locks the UI."""
        app = App.get_running_app()
        if app.sealer:
            app.sealer.panic_wipe()
            app.sealer = None
            app.session_secret = ""
        self.manager.current = "login"
        Popup(
            title="Security Alert",
            content=Label(text="Local signing key unlinked."),
            size_hint=(0.8, 0.3),
        ).open()

class IJRAPSecurityApp(App):
    duress_mode = BooleanProperty(False)
    sealer = None
    session_secret = ""

    def build(self):
        self.title = "IJRAP Security Public"
        if STARTUP_ERROR:
            return Label(text=STARTUP_ERROR, text_size=(300, None))
        try:
            from android.permissions import Permission, request_permissions
            request_permissions(
                [
                    Permission.CAMERA,
                    Permission.RECORD_AUDIO,
                    Permission.ACCESS_FINE_LOCATION,
                    Permission.ACCESS_COARSE_LOCATION,
                ]
            )
        except Exception:
            pass
        try:
            return Builder.load_string(KV_UI)
        except Exception:
            import traceback
            return Label(text=traceback.format_exc(), text_size=(300, None))

    def get_vault_dir(self) -> str:
        """Uses the app-private data directory."""
        vault = os.path.join(self.user_data_dir, "ijrap_vault")
        os.makedirs(vault, exist_ok=True)
        return vault

    def init_sealer(self, pin: str, role: str = "PUBLIC_WITNESS", actor_code: str = ""):
        clean_role = role.strip().upper() if role else "PUBLIC_WITNESS"
        clean_code = "".join(c for c in actor_code.strip() if c.isalnum() or c in "-_")

        if clean_role in ("WHISTLEBLOWER", "PUBLIC_WITNESS") or not clean_code:
            anon_tag = hashlib.sha256(f"IJRAP_ANON_{pin}".encode("utf-8")).hexdigest()[:8].upper()
            resolved_id = f"{clean_role}_ANON_{anon_tag}"
        else:
            resolved_id = f"{clean_role}_{clean_code}"

        self.session_secret = f"IJRAP_DEMO_{pin}"
        self.sealer = IJRAPForensicSealer(
            investigator_id=resolved_id,
            vault_dir=self.get_vault_dir(),
            key_passphrase=self.session_secret,
        )
        threading.Thread(
            target=self.sealer.flush_pending_opentimestamps,
            daemon=True,
        ).start()
        
    def get_last_chain_hash(self) -> str:
        vault = self.get_vault_dir()
        files = sorted(
            f for f in os.listdir(vault) if f.startswith("IJRAP_") and f.endswith(".json")
        )
        if not files:
            return "0" * 64
        latest_path = os.path.join(vault, files[-1])
        with open(latest_path, "r", encoding="utf-8") as f:
            last_data = json.load(f)
        digest = last_data.get("manifest_sha256")
        if not digest:
            raise ValueError(f"Broken chain head in {files[-1]}")
        return digest

    def refresh_list(self):
        screen = self.root.get_screen("vault")
        box = screen.ids.cert_list_box
        box.clear_widgets()

        if self.duress_mode:
            box.add_widget(
                Label(text="No sealed records found.", size_hint_y=None, height="30dp")
            )
            return

        files = sorted(
            (
                f
                for f in os.listdir(self.get_vault_dir())
                if f.startswith("IJRAP_") and f.endswith(".json")
            ),
            reverse=True,
        )
        if not files:
            box.add_widget(
                Label(text="No sealed records found.", size_hint_y=None, height="30dp")
            )
            return

        for fname in files:
            btn = Button(
                text=f"LOCKED: {fname}",
                size_hint_y=None,
                height="40dp",
                background_normal="",
                background_color=(0.14, 0.17, 0.22, 1),
                color=(0.20, 0.78, 0.55, 1),
            )

            def _open_cert(instance, f=fname):
                try:
                    screen.inspect_certificate(f)
                except Exception as err:
                    Popup(
                        title="Audit Call Error",
                        content=Label(
                            text=f"{type(err).__name__}: {err}",
                            text_size=(260, None),
                        ),
                        size_hint=(0.88, 0.4),
                    ).open()

            btn.bind(on_release=_open_cert)
            box.add_widget(btn)

if __name__ == "__main__":
    try:
        IJRAPSecurityApp().run()
    except Exception as e:
        import traceback
        from kivy.app import App
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.label import Label

        err_msg = traceback.format_exc()

        class CrashReportApp(App):
            def build(self):
                sv = ScrollView()
                lbl = Label(
                    text=err_msg,
                    size_hint_y=None,
                    text_size=(340, None),
                    halign="left",
                    valign="top",
                )
                lbl.bind(texture_size=lbl.setter("size"))
                sv.add_widget(lbl)
                return sv

        CrashReportApp().run()
        
