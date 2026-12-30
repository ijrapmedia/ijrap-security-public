# IJRAP Security: Multi-Stream Forensic Truth-Preservation Core

**[Download Android APK (v1.0.4)](https://github.com/ijrapmedia/ijrap-security-public/actions/runs/49227377819/artifacts/16723362926)**

> **Mobile Quick Test:** Standard PIN `1234` · Duress Decoy PIN `9999`
`


**Founding Author & Sovereign Copyright Holder:** ADZE Kossivi Edem (IJRAP LABS / IJRAP Media)  
**Academic Reference:** Zenodo: https://zenodo.org/record/23139273 | **ORCID:** https://orcid.org/0009-0009-0018-6734 | MediarXiv: https://doi.org/10.33767/osf.io/4m5c6_v2   
**Status:** Open-Source Public Reference Implementation (GNU AGPLv3 – Schema `IJRAP-SANDBOX-CERT-v4`)

---

## Mission & Overview

The core mission of **IJRAP Security** is to secure empirical field data at its source using cryptographic fingerprints. Designed to counter deepfakes, staged investigations, metadata tampering, and hostile field conditions (zero-internet, risk of seizure), it transforms standard mobile and desktop devices into tamper-proof evidence vaults by uniting investigative reporting with forensic science.

Our strategic focus is on **public witnesses (citizens), independent journalists, researchers, whistleblowers, and NGOs** who need mathematically verifiable chains of custody. Engineered around strict **Zero-Gallery** capture and in-memory (`RAM`) processing, IJRAP Security respects mobile application sandboxing and avoids exposing unencrypted gallery artifacts.

---
## 📱 Working Mobile Prototype (`v1.0.4` — Live Screenshots)

**100% Free & Open-Source for Public Interest:** IJRAP Security is—and will always remain—**100% free** for journalists, whistleblowers, human rights defenders, and the general public (`PUBLIC_WITNESS`). It is a non-commercial, public-interest defense tool built to protect truth on the ground.

| 1. Sandbox & Mission PIN Access | 2. Zero-Gallery RAM Capture | 3. Cryptographic Vault Sealing |
| :---: | :---: | :---: |
| <img width="240" height="854" alt=" 01-pin-access" src="https://github.com/user-attachments/assets/3612b449-ab68-4316-8db2-56734394245e" /> | <img width="240" height="854" alt=" 02-zero-gallery-capture" src="https://github.com/user-attachments/assets/2005c7c9-df75-417f-adc6-cb570899aec3" /> |<img width="480" height="854" alt="03-sealed-vault" src="https://github.com/user-attachments/assets/2aa8c8ec-da08-4d07-a8cd-09c2bf6ad9a9" /> |
| **Session & Duress Control:** Free access for citizens (`PUBLIC_WITNESS`) and Press Mission Codes, protected by a silent emergency wipe (`9999` duress PIN). | **Zero-Gallery Pipeline:** Direct `PHOTO (0-GAL)`, `AUDIO (0-GAL)`, and `VIDEO (0-GAL)` capture into volatile RAM with instant `PANIC WIPE`—never touching the public gallery. | **Verifiable Proof Output:** Generates a locked JSON manifest with device UTC timestamp, SHA-256 digest, and offline-ready OpenTimestamps (`OTS`) anchoring. |

> **🤝 Looking for Co-Production, Grants & Engineering Partners:**  
> The core cryptographic engine, Zero-Gallery workflow, and environmental telemetry are live in `v1.0.4` and open for audit. We are seeking **Android NDK / Security engineers, civic-tech foundations, and co-production partners** to finalize hardware-backed attestation (Android Keystore / StrongBox) and native Camera2 bridging.  
> *Note on Sustainability:* While the app is **100% free for journalists, whistleblowers, and citizens** under AGPLv3, optional enterprise/institutional licensing is available solely to fund long-term maintenance and keep public-interest access permanently free.
>

## Core Technical Capabilities

* **In-Memory (RAM) Monolithic Sealing (`.ijrap` / `.ijrap.enc`):** Assembles live audio, video, photo buffers, written testimony, and field integrity telemetry strictly in volatile memory (`io.BytesIO`) into a single deterministic container (`mtime=0`, canonical UTF-8 JSON) before encryption and disk write.
* **Dual Cryptographic Hashing & Ed25519 Signatures:** Generates dual digests (**SHA-256 + SHA3-512**) and signs canonical manifests using per-profile **Ed25519** device keys stored in password-encrypted PKCS#8 `.pem` files (`PBKDF2-HMAC-SHA256`, 480,000 iterations).
* **Cryptographic Hash Chaining (`manifest_sha256`):** Links sequential evidence certificates (`<bundle_id>.json`) via `previous_chain_hash`, guaranteeing tamper-evident immutability inside mobile sandboxes so intermediate records cannot be silently deleted or rewritten.
* **Device Integrity & Anti-Staging Telemetry (`field_signals.py`):** Captures hardware monotonic clock deltas (`SystemClock.elapsedRealtime`), aborted capture counts, and Android environment signals (`Build.TAGS` test-keys, `su`/Magisk presence, active debuggers, `mock_location`, and `LENS_FACING_EXTERNAL` virtual/external cameras) directly inside the signed report.
* **Anti-Seizure Encryption & Panic Wipe (Tella-Inspired):** Encrypts the entire `.ijrap` container in RAM prior to storage (`.ijrap.enc` using PBKDF2-HMAC-SHA256 + Fernet AES-128-CBC-HMAC-SHA256) with `allow_backup = False`, complemented by an emergency `panic_wipe()` function to destroy the local signing key.
* **Decentralized Timestamping & Offline Queue (OpenTimestamps):** Anchors the 32-byte SHA-256 manifest digest onto the Bitcoin blockchain via OpenTimestamps (`.ijrap.ots`) when online, and automatically queues offline captures (`pending_ots.json`) for background synchronization when connectivity returns.

---

## Role-Based Cryptographic Profiles

To balance judicial accountability with source protection, IJRAP Security supports four operational profiles at login, generating a dedicated **Ed25519** keypair (`investigator_id`) for each role:

| Role Profile | Optional Code / Credential | Sealed `investigator_id` Format | Operational Use Case |
| :--- | :--- | :--- | :--- |
| **`PUBLIC_WITNESS`** *(Default)* | Leave blank (or initials) | `PUBLIC_WITNESS_ANON_<HASH>` | Citizens, eyewitnesses, and public observers capturing live events without registration barriers. |
| **`JOURNALIST`** | Press card / Newsroom ID | `JOURNALIST_<CODE>` | Reporters and correspondents binding verifiable professional accountability to field dispatches. |
| **`RESEARCHER`** | Mission / Lab protocol ID | `RESEARCHER_<CODE>` | Academic researchers, NGOs, and human-rights or environmental monitors ensuring methodological traceability. |
| **`WHISTLEBLOWER`** | Always ignored (strict anonymity) | `WHISTLEBLOWER_ANON_<HASH>` | Confidential sources exposed to retaliation; preserves civil anonymity while proving multi-report source continuity. |

---

## "Zero-Gallery" Architecture & Volatile Memory (RAM) Sealing

IJRAP Security eliminates pre-fabricated or gallery-imported media tampering on mobile devices:

* **Strict Zero-Gallery Capture (`main.py` & `buildozer.spec`):** Shared external storage read/write permissions and gallery file pickers are completely removed. Media streams are captured live via hardware sensors into app-private volatile cache (`volatile_capture/.nomedia`) and sealed directly in RAM.
* **Zero Plaintext Disk Footprint:** Unsealed archives are never written to shared storage, preventing file substitution or post-capture editing prior to AES encryption.

---

## Prerequisites

* **Python 3.10 or higher** must be installed on your machine (verify with `python --version`).
* **Dependencies:** `kivy==2.3.0`, `cryptography>=42.0.0`, and `plyer` (listed in `requirements.txt`).

---

## Installation

1. Clone the repository:
```bash
git clone https://github.com
cd ijrap-security-public
```

2. Install the required dependencies:
```bash
pip install -r requirements.txt
```

---

## Usage

### 1. Sealing Evidence Programmatically (`ijrap_seal.py`)

```python
from ijrap_seal import IJRAPForensicSealer

sealer = IJRAPForensicSealer(
    investigator_id="JOURNALIST_FIELD-01",
    vault_dir="./vault",
    key_passphrase="YourStrongKeyPassphrase",
)

cert = sealer.seal_in_memory_bundle(
    title="Field Observation 01",
    written_report="Factual statement recorded on site.",
    previous_chain_hash="0" * 128,
    media_buffers={
        "photo": ("evidence.jpg", b"...raw_image_bytes..."),
    },
    gps_coords=(6.1319, 1.2228),
    encryption_passphrase="YourStrongVaultPassphrase",
    enable_opentimestamps=True,
)

print("Bundle ID:", cert["bundle_id"])
print("Sealed Block:", cert["monolithic_block_file"])
print("SHA3-512 Digest:", cert["sha3_512_digest"])
```

### 2. Mobile App Prototype (`main.py` – v1.0.3)

* **Android APK Download:** Download the latest pre-built Android APK directly from the GitHub Releases page : https://github.com/ijrapmedia/ijrap-security-public/releases (use PIN `1234` for standard vault, or `9999` for decoy mode).
* **Role-Based Vault Login & Duress PIN:** Select `PUBLIC_WITNESS`, `JOURNALIST`, `RESEARCHER`, or `WHISTLEBLOWER` before unlocking (`1234` standard vault / `9999` decoy empty view for forced unlocking scenarios).
* **Zero-Gallery Live Capture:** Record live photo, audio, or video streams directly from device sensors and seal them in RAM with written field notes, GPS coordinates, integrity telemetry, and OpenTimestamps.
* **Automatic Offline OTS Sync:** Background worker automatically flushes queued offline timestamps (`pending_ots.json`) upon network reconnection.
* **Interactive Certificate Audit:** Tap any sealed `.json` record inside the sandbox list to inspect its UTC timestamp, SHA3-512 digest, Ed25519 signature, and chain hash.
* **One-Tap Panic Wipe:** Immediate deletion of the local encrypted Ed25519 private key from the app sandbox.
* **Automated CI & APK Pipeline:** Configured via `buildozer.spec` and GitHub Actions (`.github/workflows/main.yml`) with automated `pytest` forensic integrity core

To run the mobile UI locally on a desktop for testing:
```bash
python main.py
```

### 3. Independent Verification & Unpacking (`verify_and_unpack.py`)

Audit any public certificate (`<bundle_id>.json`), verify Ed25519 signatures and chain hashes, decrypt `.ijrap.enc` containers, and extract verified files:

```bash
python verify_and_unpack.py ./vault/IJRAP_20261117T100000Z_ab12cd34.json IJRAP_DEMO_1234
```

---

## Roadmap, Co-Production & Open Collaboration

This functional MVP (`v1.0.4`) is open for academic co-production, institutional partnerships, and independent security audits. We welcome security engineers, mobile developers, universities, and civic-tech contributors to open Issues or Pull Requests on the following milestones:

* **Hardware-Backed Attestation:** Migrating Ed25519 device signing keys into hardware-backed **Android Keystore / StrongBox** and **iOS Secure Enclave** with Google Play Integrity / Key Attestation.
* **Runtime Anti-Tampering & Anti-Hooking (NDK):** Native C/C++ memory protection against dynamic instrumentation (Frida, Xposed, Zygisk), debugger attachment (ptrace), and screen capture (FLAG_SECURE) on compromised or rooted devices.
* **Native Hardware Camera2 / CameraX Bridge:** Streaming raw sensor frames directly into memory buffers (`media_buffers`) with explicit RAM zeroization.
* **NIST Post-Quantum Standardization:** Integrating NIST-standardized PQ signature schemes (ML-DSA / SLH-DSA) alongside Ed25519.

---

## License & Contact

* **Open-Source Public Edition (IJRAP Security Public):** Released freely under the **GNU Affero General Public License v3.0 (GNU AGPLv3)** for citizens, independent journalists, researchers, whistleblowers, and public-interest use. Under AGPLv3, any modification or private/network deployment requires full disclosure of the modified source code under the same license.
* **Methodology & Documentation (Zenodo):** The IJRAP whitepaper and conceptual framework : https://zenodo.org/record/23139273  are licensed under CC BY-NC-ND 4.0.
    
* **Institutional & Commercial Enterprise License:** NGOs, newsrooms, banks, universities, corporations, or government institutions wishing to customize, integrate, or deploy IJRAP Security internally on private servers without AGPLv3 source-disclosure obligations—and in strict compliance with international human rights and data-protection standards—must obtain a dedicated commercial license agreement from **IJRAP LABS / ADZE Kossivi Edem**.
* **Official Representation, Grants & Commercial Licensing (US Administrative Partner):** Institutional grants, sub-awards, enterprise commercial licenses, and formal partnerships are administered by **WriteFlow Agency, LLC** (Minnesota, USA), authorized administrative representative for IJRAP Security / IJRAP LABS.
  * **Authorized Representative & Manager:** Sika Adze
  * **Administrative & Licensing Inquiries:** `adzesik5@gmail.com` 
* **Creator, Technical Architecture & Security Audits:** For core technical inquiries, cryptographic audits, and open-source collaboration, contact the Founder & Principal Architect (**ADZE Kossivi Edem**) at `ijraplabs@proton.me` | `imoadze1@gmail.com`.
  
