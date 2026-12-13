import os
import tempfile
from field_signals import FieldFrictionTracker, collect_integrity_signals
from ijrap_seal import IJRAPForensicSealer

def test_in_memory_bundle_sealing():
    with tempfile.TemporaryDirectory() as tmp_dir:
        sealer = IJRAPForensicSealer(
            investigator_id="TEST-LOME-01",
            vault_dir=tmp_dir,
            key_passphrase="TestKeyPassword123!",
        )
        tracker = FieldFrictionTracker()
        tracker.mark_capture_start()
        tracker.mark_capture_aborted()
        enriched_report = tracker.consume_for_report(
            base_note="Automated CI integrity check.",
            location_provider="gps",
        )

        cert = sealer.seal_in_memory_bundle(
            title="Test Field Report",
            written_report=enriched_report,
            previous_chain_hash="0" * 128,
            media_buffers={"photo": ("test.jpg", b"fake_image_bytes")},
            gps_coords=(6.1319, 1.2228),
            encryption_passphrase="TestVaultPassword123!",
            enable_opentimestamps=False,
        )
        assert "bundle_id" in cert
        assert len(cert["sha3_512_digest"]) == 128
        assert os.path.exists(os.path.join(tmp_dir, cert["monolithic_block_file"]))
        assert tracker.aborted_captures == 0


def test_field_signals_and_integrity_telemetry():
    signals = collect_integrity_signals()
    assert signals["platform"] == "non_android"
    assert isinstance(signals["integrity_warnings"], list)

    tracker = FieldFrictionTracker()
    tracker.mark_capture_start()
    tracker.mark_capture_aborted()
    enriched_note = tracker.consume_for_report(
        base_note="Observation terrain.",
        location_provider="gps",
    )

    assert "Observation terrain." in enriched_note
    assert "aborted_captures_since_last_seal: 1" in enriched_note
    assert "location_provider: gps" in enriched_note
    assert "platform: non_android" in enriched_note
    assert "integrity_warnings: none" in enriched_note
    assert tracker.aborted_captures == 0

def test_offline_opentimestamps_queue(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp_dir:
        sealer = IJRAPForensicSealer(
            investigator_id="TEST-LOME-02",
            vault_dir=tmp_dir,
            key_passphrase="TestKeyPassword123!",
        )

        # 1. Simule une coupure réseau sur le terrain
        monkeypatch.setattr(sealer, "anchor_to_opentimestamps", lambda digest, bid: None)

        cert = sealer.seal_in_memory_bundle(
            title="Offline Field Capture",
            written_report="Capture sans réseau.",
            previous_chain_hash="0" * 128,
            encryption_passphrase="TestVaultPassword123!",
            enable_opentimestamps=True,
        )
        assert cert["opentimestamps_proof"] == "pending_offline"
        assert os.path.exists(sealer.pending_ots_path)

        # 2. Simule le retour du réseau et la synchronisation automatique
        fake_ots_file = os.path.join(tmp_dir, f"{cert['bundle_id']}.ijrap.ots")
        with open(fake_ots_file, "wb") as f:
            f.write(b"fake_ots_receipt")

        monkeypatch.setattr(sealer, "anchor_to_opentimestamps", lambda digest, bid: fake_ots_file)
        synced = sealer.flush_pending_opentimestamps()

        assert cert["bundle_id"] in synced
        assert sealer._load_pending_ots() == []
        
