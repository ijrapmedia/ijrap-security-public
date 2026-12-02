import io
import json
from datetime import datetime, timezone

try:
    from c2pa import Builder, Signer
    try:
        from c2pa import C2paSigningAlg as SigningAlg, C2paSignerInfo
    except ImportError:
        from c2pa import SigningAlg
        C2paSignerInfo = None
    C2PA_AVAILABLE = True
except ImportError:
    Builder = None
    Signer = None
    SigningAlg = None
    C2paSignerInfo = None
    C2PA_AVAILABLE = False


class IJRAPC2PABridge:
    """
    Pont d'interopérabilité C2PA Content Credentials (100% en mémoire RAM).
    Embarque l'empreinte forensique SHA3-512 et l'ID de chaîne IJRAP
    dans un manifeste standardisé C2PA (ou génère un manifeste JSON portable sur Android).
    """

    def __init__(self, cert_pem: bytes, key_pem: bytes, tsa_url: str = None):
        self.c2pa_enabled = C2PA_AVAILABLE
        self.signer = None

        if not self.c2pa_enabled:
            return

        if C2paSignerInfo is not None:
            info = C2paSignerInfo(
                alg=SigningAlg.ES256,
                sign_cert=cert_pem,
                private_key=key_pem,
                ta_url=tsa_url,
            )
            self.signer = Signer.from_info(info)
        else:
            self.signer = Signer.from_info(
                alg=SigningAlg.ES256,
                sign_cert=cert_pem,
                private_key=key_pem,
                tsa_url=tsa_url,
            )

    def build_manifest(
        self,
        title: str,
        investigator_id: str,
        bundle_id: str,
        sha3_512_digest: str,
        gps_coords: tuple[float, float] | None = None,
    ) -> dict:
        return {
            "claim_generator": "IJRAP_Security_Core/3.0",
            "title": title,
            "assertions": [
                {
                    "label": "c2pa.actions",
                    "data": {
                        "actions": [
                            {
                                "action": "c2pa.created",
                                "digitalSourceType": "http://iptc.org",
                                "when": datetime.now(timezone.utc).isoformat(),
                                "softwareAgent": "IJRAP LABS Forensic Core",
                            }
                        ]
                    },
                },
                {
                    "label": "org.ijrap.forensic.seal",
                    "data": {
                        "investigator_id": investigator_id,
                        "bundle_id": bundle_id,
                        "sha3_512_digest": sha3_512_digest,
                        "gps_coords": list(gps_coords) if gps_coords else None,
                    },
                },
            ],
        }

    def sign_stream_in_memory(
        self,
        media_bytes: bytes,
        mime_type: str,
        title: str,
        investigator_id: str,
        bundle_id: str,
        sha3_512_digest: str,
        gps_coords: tuple[float, float] | None = None,
    ) -> bytes:
        """
        Prend un média brut en RAM, attache un manifeste C2PA signé si le SDK natif
        est présent, sinon retourne les octets bruts sans bloquer l'application mobile.
        """
        if not self.c2pa_enabled or self.signer is None:
            return media_bytes

        manifest_definition = self.build_manifest(
            title=title,
            investigator_id=investigator_id,
            bundle_id=bundle_id,
            sha3_512_digest=sha3_512_digest,
            gps_coords=gps_coords,
        )

        builder = Builder(manifest_definition)
        source_stream = io.BytesIO(media_bytes)
        dest_stream = io.BytesIO()

        try:
            builder.sign(self.signer, mime_type, source_stream, dest_stream)
        except TypeError:
            builder.sign(
                signer=self.signer,
                format=mime_type,
                source=source_stream,
                dest=dest_stream,
            )

        return dest_stream.getvalue()
                
