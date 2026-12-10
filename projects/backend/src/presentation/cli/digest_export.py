"""Save the two files produced by a CLI digest export."""
from ...application.digest_snapshot import save_digest_snapshot
from ...domain.models.morning_digest import MorningDigest
from ...domain.ports.digest_repository import DigestRepository
from ...domain.ports.digest_writer import DigestWriter


def export_digest(
    digest: MorningDigest, repository: DigestRepository, writer: DigestWriter
) -> str:
    """Save the history snapshot and then publish the Markdown report."""
    _, location = save_digest_snapshot(digest, repository)
    try:
        writer.write(digest)
    except OSError as error:
        raise OSError(
            f"JSON snapshot saved to {location}; Markdown export failed: {error}"
        ) from error
    return location
