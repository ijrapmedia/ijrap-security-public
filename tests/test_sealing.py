import os
import tempfile
from ijrap_seal import IJRAPForensicSealer

def test_in_memory_bundle_sealing():
    with tempfile.TemporaryDirectory() as tmp_dir:
        sealer = IJRAPForensicSealer(
            investigator_id="TEST-LOME-01",
            vault_dir=tmp_dir,
            key_passphrase="TestKeyPassword123!",
        )
        cert = sealer.seal_in_memory_bundle(
            title="Test Field Report",
            written_report="Automated CI integrity check.",
            previous_chain_hash="0" * 128,
            media_buffers={"photo": ("test.jpg", b"fake_image_bytes")},
            gps_coords=(6.1319, 1.2228),
            encryption_passphrase="TestVaultPassword123!",
            enable_opentimestamps=False,
        )
        assert "bundle_id" in cert
        assert len(cert["sha3_512_digest"]) == 128
        assert os.path.exists(os.path.join(tmp_dir, cert["monolithic_block_file"]))
      
