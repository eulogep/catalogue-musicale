"""Moteur de gouvernance des contenus (ADR-0003). Fonctions pures, sans E/S."""
from dataclasses import dataclass
from enum import Enum

# Licences dont la reproduction privée pour écoute est clairement permise.
COMPATIBLE_LICENSES = {
    "personal-owned",       # fichier dont l'utilisateur atteste détenir les droits / une copie licite
    "CC0-1.0", "PDM",       # domaine public
    "CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-NC-4.0", "CC-BY-NC-SA-4.0",
    "CC-BY-ND-4.0", "CC-BY-NC-ND-4.0",
}


class Decision(str, Enum):
    PUBLISH = "PUBLISHED"
    QUARANTINE = "QUARANTINE"
    REJECT = "REJECTED"


@dataclass(frozen=True)
class SourceInfo:
    id: str
    enabled: bool
    rejected: bool


@dataclass(frozen=True)
class LicenseClaim:
    license_code: str | None
    can_stream: bool
    declared_by: str | None
    authorization_ref: str | None = None


def decide(source: SourceInfo, claim: LicenseClaim) -> tuple[Decision, str]:
    """Décide du sort d'un import. En cas de doute : QUARANTINE (validation humaine)."""
    if source.rejected:
        return Decision.REJECT, f"source interdite : {source.id}"
    if not source.enabled:
        return Decision.REJECT, f"source non activée : {source.id}"
    if claim.license_code is None:
        return Decision.QUARANTINE, "licence inconnue"
    if claim.license_code not in COMPATIBLE_LICENSES:
        return Decision.QUARANTINE, f"licence non reconnue : {claim.license_code}"
    if not claim.can_stream:
        return Decision.QUARANTINE, "droit d'écoute non déclaré"
    if claim.declared_by is None:
        return Decision.QUARANTINE, "attestation manquante"
    if claim.license_code == "personal-owned" and not claim.authorization_ref:
        return Decision.QUARANTINE, "preuve ou référence d'autorisation manquante"
    return Decision.PUBLISH, "licence compatible et attestée"
