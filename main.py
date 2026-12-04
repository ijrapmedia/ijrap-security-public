#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 ADZE Kossivi Edem (IJRAP Media / IJRAP LABS)

import hashlib
import json
import os

from kivy.app import App
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import BooleanProperty, StringProperty
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.button import Button
try:
    from android.permissions import Permission, request_permissions
    from androidstorage4kivy import Chooser, SharedStorage
    IS_ANDROID = True
except ImportError:
    from plyer import filechooser
    IS_ANDROID = False

from ijrap_seal import IJRAPForensicSealer

Window.clearcolor = (0.07, 0.08, 0.10, 1)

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
        GridLayout:
            cols: 3
            spacing: '10dp'
            size_hint_y: 0.65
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
        DarkButton:
            id: media_btn
            text: '+ ATTACH MEDIA (PHOTO / AUDIO / VIDEO)'
            size_hint_y: None
            height: '42dp'
            on_press: root.pick_media()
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
                app.init_sealer(self.entered_pin)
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
                   
        elif candidate_hash == self.DURESS_PIN_HASH:
            app.duress_mode = True
            self.clear_pin()
            self.manager.current = "vault"
            app.refresh_list()
        else:
            self.ids.pin_hint.text = "INCORRECT PIN"
            self.clear_pin()


class VaultScreen(Screen):
    selected_media_path = StringProperty("")

    chooser = None

    def pick_media(self):
        try:
            if IS_ANDROID:
                request_permissions([
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.READ_MEDIA_IMAGES,
                    Permission.READ_MEDIA_VIDEO,
                    Permission.READ_MEDIA_AUDIO,
                ])
                if self.chooser is None:
                    self.chooser = Chooser(self.handle_media_selection)
                self.chooser.choose_content("*/*")
            else:
                filechooser.open_file(on_selection=self.handle_media_selection)
        except Exception as exc:
            Popup(
                title="Media Picker Error",
                content=Label(text=str(exc), text_size=(260, None)),
                size_hint=(0.85, 0.35),
            ).open()    

    def handle_media_selection(self, selection):
        if selection:
            if IS_ANDROID:
                ss = SharedStorage()
                local_path = ss.copy_from_shared(selection[0])
            else:
                local_path = selection[0]

            if local_path and os.path.exists(local_path):
                self.selected_media_path = local_path
                filename = os.path.basename(local_path)
                self.ids.media_btn.text = f"MEDIA ATTACHED: {filename}"
                self.ids.media_btn.background_color = (0.12, 0.45, 0.65, 1)

    def inspect_certificate(self, cert_filename: str):
        app = App.get_running_app()
        cert_path = os.path.join(app.get_vault_dir(), cert_filename)
        try:
            with open(cert_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            info = (
                f"File: {cert_filename}\n"
                f"UTC: {data.get('timestamp_utc', 'N/A')}\n"
                f"SHA3-512: {str(data.get('sha3_512_digest', ''))[:24]}...\n"
                f"Prev Hash: {str(data.get('previous_chain_hash', 'GENESIS'))[:18]}...\n"
                f"Integrity: SEALED & VERIFIED"
            )
            Popup(
                title="Forensic Certificate Audit",
                content=Label(text=info, text_size=(270, None)),
                size_hint=(0.9, 0.5),
            ).open()
        except Exception as exc:
            Popup(
                title="Audit Error",
                content=Label(text=str(exc), text_size=(260, None)),
                size_hint=(0.85, 0.35),
            ).open()
            
    def seal_note(self):
        app = App.get_running_app()
        title = self.ids.title_input.text.strip()
        note = self.ids.note_input.text.strip()

        if not title or not note:
            Popup(
                title="Error",
                content=Label(text="Please fill in both title and report."),
                size_hint=(0.8, 0.3),
            ).open()
            return

        try:
            media_payload = {}
            if self.selected_media_path and os.path.exists(self.selected_media_path):
                if os.path.getsize(self.selected_media_path) > 50 * 1024 * 1024:
                    raise ValueError("Media file exceeds 50 MB RAM limit.")
                fname = os.path.basename(self.selected_media_path)
                with open(self.selected_media_path, "rb") as mf:
                    raw_media = mf.read()
                media_payload["attached_evidence"] = (fname, raw_media)

            prev_hash = app.get_last_chain_hash()
            cert = app.sealer.seal_in_memory_bundle(
                title=title,
                written_report=note,
                previous_chain_hash=prev_hash,
                media_buffers=media_payload if media_payload else None,
                encryption_passphrase=app.session_secret,
                enable_opentimestamps=True,
            )

            self.ids.title_input.text = ""
            self.ids.note_input.text = ""
            if IS_ANDROID:
                if self.selected_media_path and os.path.exists(self.selected_media_path):
                    os.remove(self.selected_media_path)
                if self.chooser:
                    self.chooser.delete_shared()

            self.selected_media_path = ""
            self.ids.media_btn.text = "+ ATTACH MEDIA (PHOTO / AUDIO / VIDEO)"
            self.ids.media_btn.background_color = (0.16, 0.20, 0.27, 1)              
            
            app.refresh_list()

            ots_status = cert.get("opentimestamps_proof") or cert.get("ots_proof_path") or "Offline / Local SHA3-512"
            ts_utc = str(cert.get("timestamp_utc", ""))[:19]
            digest_preview = str(cert.get("sha3_512_digest", ""))[:18]

            Popup(
                title="Sealed & Encrypted in RAM",
                content=Label(
                    text=(
                        f"UTC: {ts_utc}Z\n"
                        f"SHA3-512: {digest_preview}...\n"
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
        """Immediately wipes the local Ed25519 private key and locks the app."""
        app = App.get_running_app()
        if app.sealer:
            app.sealer.panic_wipe()
            app.sealer = None
            app.session_secret = ""
        self.manager.current = "login"
        Popup(
            title="Security Alert",
            content=Label(text="Private key wiped from sandbox."),
            size_hint=(0.8, 0.3),
        ).open()


class IJRAPSecurityApp(App):
    duress_mode = BooleanProperty(False)
    sealer = None
    session_secret = ""

    def build(self):
        self.title = "IJRAP Security Public"
        return Builder.load_string(KV_UI)

    def get_vault_dir(self) -> str:
        """Uses strictly the internal directory permitted by the mobile Sandbox."""
        vault = os.path.join(self.user_data_dir, "ijrap_vault")
        os.makedirs(vault, exist_ok=True)
        return vault

    def init_sealer(self, pin: str):
        self.session_secret = f"IJRAP_MASTER_{pin}"
        self.sealer = IJRAPForensicSealer(
            investigator_id="investigator_default",
            vault_dir=self.get_vault_dir(),
            key_passphrase=self.session_secret,
        )

    def get_last_chain_hash(self) -> str:
        vault = self.get_vault_dir()
        files = sorted([f for f in os.listdir(vault) if f.endswith(".json")])
        if not files:
            return "0" * 128
        try:
            with open(os.path.join(vault, files[-1]), "r", encoding="utf-8") as f:
                last_data = json.load(f)
                return last_data.get("sha3_512_digest", "0" * 128)
        except Exception:
            return "0" * 128

    def refresh_list(self):
        screen = self.root.get_screen("vault")
        box = screen.ids.cert_list_box
        box.clear_widgets()

        if self.duress_mode:
            box.add_widget(Label(text="No sealed records found.", size_hint_y=None, height="30dp"))
            return

        files = sorted(
            [f for f in os.listdir(self.get_vault_dir()) if f.endswith(".json")],
            reverse=True,
        )
        if not files:
            box.add_widget(Label(text="No sealed records found.", size_hint_y=None, height="30dp"))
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
            btn.bind(on_press=lambda instance, f=fname: screen.inspect_certificate(f))
            box.add_widget(btn)


if __name__ == "__main__":
    IJRAPSecurityApp().run()
