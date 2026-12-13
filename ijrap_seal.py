#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 ADZE Kossivi Edem (IJRAP Media / IJRAP LABS)

import base64
import hashlib
import io
import json
import os
import ssl
import tarfile
import time
import urllib.request
import uuid
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple

from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

try:
    from c2pa_bridge import IJRAPC2PABridge
    C2PA_AVAILABLE = True
except ImportError:
    IJRAPC2PABridge = None
    C2PA_AVAILABLE = False


def canonical_json_bytes(payload: dict) -> bytes:
    """Deterministic UTF-8 JSON encoding for hashing and signing."""
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


class IJRAPForensicSealer:
    """
    Forensic bundle sealer for app-private storage.
    Hashes, signs (Ed25519), and encrypts provided byte buffers.
    Does not prove that upstream camera capture avoided temporary files.
    """

    SCHEMA = "IJRAP-SANDBOX-CERT-v4"
    KDF_ITERATIONS = 480000

    def __init__(self, investigator_id: str, vault_dir: str, key_passphrase: str):
        self.investigator_id = investigator_id
        self.storage_dir = vault_dir
        self.key_storage_dir = os.path.join(vault_dir, ".ijrap_keystore")
        self.pending_ots_path = os.path.join(self.key_storage_dir, "pending_ots.json")
        os.makedirs(self.storage_dir, exist_ok=True)
        os.makedirs(self.key_storage_dir, exist_ok=True)
        self._private_key, self.public_key_hex = self._load_or_create_device_keys(
            key_passphrase
        )

    def _load_or_create_device_keys(
        self, passphrase: str
    ) -> Tuple[ed25519.Ed25519PrivateKey, str]:
        priv_path = os.path.join(
            self.key_storage_dir, f"{self.investigator_id}_ed25519.pem"
        )
        pwd_bytes = passphrase.encode("utf-8")

        if os.path.exists(priv_path):
            with open(priv_path, "rb") as kf:
                private_key = serialization.load_pem_private_key(
                    kf.read(), password=pwd_bytes, backend=default_backend()
                )
        else:
            private_key = ed25519.Ed25519PrivateKey.generate()
            pem_bytes = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.BestAvailableEncryption(pwd_bytes),
            )
            with open(priv_path, "wb") as kf:
                kf.write(pem_bytes)
                kf.flush()
                os.fsync(kf.fileno())
            try:
                os.chmod(priv_path, 0o600)
            except OSError:
                pass

        pub_bytes = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        return private_key, pub_bytes.hex()

    @staticmethod
    def hash_bytes(data: bytes, filename: str) -> dict:
        return {
            "filename": filename,
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "sha3_256": hashlib.sha3_256(data).hexdigest(),
        }

    def sign_digest(self, hex_digest: str) -> str:
        return self._private_key.sign(bytes.fromhex(hex_digest)).hex()

    @classmethod
    def _derive_fernet_key(cls, passphrase: str, salt: bytes) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=cls.KDF_ITERATIONS,
            backend=default_backend(),
        )
        return base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))

    def anchor_to_opentimestamps(
        self, target_sha256_hex: str, bundle_id: str
    ) -> Optional[str]:
        """Submits a SHA-256 digest over verified TLS; writes a pending .ots receipt."""
        digest_bytes = bytes.fromhex(target_sha256_hex)
        calendar_url = "https://a.pool.opentimestamps.org/digest"
        ots_path = os.path.join(self.storage_dir, f"{bundle_id}.ijrap.ots")

        try:
            ctx = ssl.create_default_context()
            req = urllib.request.Request(
                calendar_url,
                data=digest_bytes,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/vnd.opentimestamps.v1",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8, context=ctx) as response:
                if response.status == 200:
                    with open(ots_path, "wb") as of:
                        of.write(response.read())
                        of.flush()
                        os.fsync(of.fileno())
                    return ots_path
        except Exception:
            return None
        return None
        
    def _load_pending_ots(self) -> list:
        if not os.path.exists(self.pending_ots_path):
            return []
        try:
            with open(self.pending_ots_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_pending_ots(self, items: list) -> None:
        with open(self.pending_ots_path, "w", encoding="utf-8") as f:
            json.dump(items, f, indent=2)
            f.flush()
            os.fsync(f.fileno())

    def _enqueue_pending_ots(self, bundle_id: str, manifest_sha256: str) -> None:
        items = self._load_pending_ots()
        if any(item.get("bundle_id") == bundle_id for item in items):
            return
        items.append(
            {
                "bundle_id": bundle_id,
                "manifest_sha256": manifest_sha256,
                "queued_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
        self._save_pending_ots(items)

    def flush_pending_opentimestamps(self) -> list:
        """Soumet les empreintes en attente dès que la connexion revient."""
        items = self._load_pending_ots()
        if not items:
            return []

        remaining = []
        anchored_ids = []
        for item in items:
            b_id = item.get("bundle_id")
            digest_hex = item.get("manifest_sha256")
            if not b_id or not digest_hex:
                continue

            ots_path = self.anchor_to_opentimestamps(digest_hex, b_id)
            if ots_path:
                anchored_ids.append(b_id)
                cert_path = os.path.join(self.storage_dir, f"{b_id}.json")
                if os.path.exists(cert_path):
                    try:
                        with open(cert_path, "r", encoding="utf-8") as cf:
                            cert_data = json.load(cf)
                        cert_data["opentimestamps_proof"] = os.path.basename(ots_path)
                        with open(cert_path, "w", encoding="utf-8") as cf:
                            json.dump(cert_data, cf, indent=2, ensure_ascii=False)
                            cf.flush()
                            os.fsync(cf.fileno())
                    except Exception:
                        pass
            else:
                remaining.append(item)

        self._save_pending_ots(remaining)
        return anchored_ids

    def panic_wipe(self) -> bool:
        """Unlinks the local software Ed25519 key (flash wear-leveling still applies)."""
        priv_path = os.path.join(
            self.key_storage_dir, f"{self.investigator_id}_ed25519.pem"
        )
        if os.path.exists(priv_path):
            os.remove(priv_path)
            return True
        return False

    def seal_in_memory_bundle(
        self,
        title: str,
        written_report: str,
        previous_chain_hash: str,
        media_buffers: Optional[Dict[str, Tuple[str, bytes]]] = None,
        gps_coords: Optional[Tuple[float, float]] = None,
        location_provider: str = "unavailable",
        consent_status: str = "unspecified",
        app_version: str = "1.0.3",
        encryption_passphrase: Optional[str] = None,
        allow_plaintext: bool = False,
        enable_opentimestamps: bool = False,
    ) -> dict:
        if not encryption_passphrase and not allow_plaintext:
            raise ValueError("encryption_passphrase is required unless allow_plaintext=True")

        bundle_id = (
            f"IJRAP_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_"
            f"{uuid.uuid4().hex[:8]}"
        )
        device_time_utc = datetime.now(timezone.utc).isoformat()
        monotonic_ns = time.monotonic_ns()

        hashed_streams = {}
        valid_buffers: Dict[str, Tuple[str, bytes]] = {}
        if media_buffers:
            for stream_type, (filename, raw_bytes) in sorted(media_buffers.items()):
                if raw_bytes:
                    safe_name = os.path.basename(filename)
                    hashed_streams[stream_type] = self.hash_bytes(raw_bytes, safe_name)
                    valid_buffers[stream_type] = (safe_name, raw_bytes)

        report_bytes = written_report.encode("utf-8")
        report_meta = self.hash_bytes(report_bytes, "written_report.txt")

        manifest = {
            "schema": self.SCHEMA,
            "bundle_id": bundle_id,
            "app_version": app_version,
            "investigator_id": self.investigator_id,
            "title": title,
            "consent_status": consent_status,
            "previous_chain_hash": previous_chain_hash,
            "clocks": {
                "device_time_utc": device_time_utc,
                "monotonic_ns": monotonic_ns,
            },
            "location": {
                "coords": list(gps_coords) if gps_coords is not None else None,
                "provider": location_provider if gps_coords is not None else "unavailable",
            },
            "report": report_meta,
            "streams": hashed_streams,
            "device_public_key_hex": self.public_key_hex,
        }
        manifest_bytes = canonical_json_bytes(manifest)
        manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        manifest_sig = self.sign_digest(manifest_sha256)

        ram_tar_buffer = io.BytesIO()
        with tarfile.open(fileobj=ram_tar_buffer, mode="w") as tar:
            for name, content in [
                ("manifest.json", manifest_bytes),
                ("written_report.txt", report_bytes),
            ]:
                info = tarfile.TarInfo(name=name)
                info.size = len(content)
                info.mtime = 0
                tar.addfile(info, io.BytesIO(content))

            for stream_type, (safe_name, raw_bytes) in sorted(valid_buffers.items()):
                info = tarfile.TarInfo(name=f"media/{stream_type}_{safe_name}")
                info.size = len(raw_bytes)
                info.mtime = 0
                tar.addfile(info, io.BytesIO(raw_bytes))

        plaintext_block_bytes = ram_tar_buffer.getvalue()
        block_sha256 = hashlib.sha256(plaintext_block_bytes).hexdigest()
        block_sha3_512_hex = hashlib.sha3_512(plaintext_block_bytes).hexdigest()
        ed25519_block_sig = self.sign_digest(block_sha256)

        kdf_salt = os.urandom(16)
        if encryption_passphrase:
            cipher = Fernet(self._derive_fernet_key(encryption_passphrase, kdf_salt))
            bytes_to_write = cipher.encrypt(plaintext_block_bytes)
            block_filename = f"{bundle_id}.ijrap.enc"
        else:
            bytes_to_write = plaintext_block_bytes
            block_filename = f"{bundle_id}.ijrap"

        final_block_path = os.path.join(self.storage_dir, block_filename)
        with open(final_block_path, "wb") as bf:
            bf.write(bytes_to_write)
            bf.flush()
            os.fsync(bf.fileno())

        ots_path = None
        if enable_opentimestamps:
            ots_path = self.anchor_to_opentimestamps(manifest_sha256, bundle_id)
            if not ots_path:
                self._enqueue_pending_ots(bundle_id, manifest_sha256)

        certificate = {
            "schema": self.SCHEMA,
            "bundle_id": bundle_id,
            "title": title,
            "timestamp_utc": device_time_utc,
            "monotonic_ns": monotonic_ns,
            "previous_chain_hash": previous_chain_hash,
            "manifest": manifest,
            "manifest_sha256": manifest_sha256,
            "ed25519_manifest_signature_hex": manifest_sig,
            "monolithic_block_file": block_filename,
            "block_sha256": block_sha256,
            "sha3_512_digest": block_sha3_512_hex,
            "device_public_key_hex": self.public_key_hex,
            "ed25519_block_signature_hex": ed25519_block_sig,
            "opentimestamps_proof": (
                os.path.basename(ots_path) if ots_path else "pending_offline"
            ),
            "encryption": {
                "is_encrypted": bool(encryption_passphrase),
                "cipher": "Fernet-AES128-CBC-HMAC-SHA256" if encryption_passphrase else "none",
                "kdf": "PBKDF2-HMAC-SHA256" if encryption_passphrase else None,
                "kdf_iterations": self.KDF_ITERATIONS if encryption_passphrase else None,
                "kdf_salt_hex": kdf_salt.hex() if encryption_passphrase else None,
            },
        }

        cert_path = os.path.join(self.storage_dir, f"{bundle_id}.json")
        with open(cert_path, "w", encoding="utf-8") as cf:
            json.dump(certificate, cf, indent=2, ensure_ascii=False)
            cf.flush()
            os.fsync(cf.fileno())

        return certificate

def attach_optional_c2pa_seal(
    media_bytes: bytes,
    mime_type: str,
    title: str,
    investigator_id: str,
    bundle_id: str,
    sha3_512_digest: str,
    cert_pem: Optional[bytes] = None,
    key_pem: Optional[bytes] = None,
    gps_coords: Optional[tuple] = None,
) -> bytes:
    """Optional partner-stage hook; returns media_bytes untouched if unconfigured."""
    if not C2PA_AVAILABLE or not cert_pem or not key_pem:
        return media_bytes

    bridge = IJRAPC2PABridge(cert_pem=cert_pem, key_pem=key_pem)
    return bridge.sign_stream_in_memory(
        media_bytes=media_bytes,
        mime_type=mime_type,
        title=title,
        investigator_id=investigator_id,
        bundle_id=bundle_id,
        sha3_512_digest=sha3_512_digest,
        gps_coords=gps_coords,
)
    
