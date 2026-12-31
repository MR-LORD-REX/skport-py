"""Opt-in local persistence of SKPORT login state."""

from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
import time
from pathlib import Path

from skport.auth.credential import Credential
from skport.errors import ConfigError


class CredentialStore:
    """Persist reusable credentials across runs in a private directory.

    The default pool keeps credentials in memory. Set `ClientConfig.login_store`
    or supply a store directly to enable persistence. JSON files omit account
    tokens but contain unencrypted SKPORT credentials and signing keys. Keep
    the directory outside source control and restrict access to the application.

    Attributes:
        root (Path): Directory containing one JSON file per account and namespace.
        namespace (str): Deployment label used to separate entries for a token.
    """

    def __init__(self, root: str | Path, *, namespace: str = "global") -> None:
        """Choose the directory and namespace without writing any files.

        Args:
            root: Private directory path. A leading `~` is expanded.
            namespace: Label included in the account lookup key. The default
                matches the global deployment.
        """
        self.root = Path(root).expanduser()
        self.namespace = namespace

    def _path(self, token: str) -> Path:
        digest = hashlib.sha256(f"{self.namespace}\0{token}".encode()).hexdigest()
        return self.root / f"{digest}.json"

    def load(self, token: str) -> Credential | None:
        """Load an account entry and restore its elapsed renewal time.

        Args:
            token: Owner-supplied account token matching the saved entry.

        Returns:
            A new [Credential][skport.auth.credential.Credential] containing
            the supplied token and stored state, or `None` for a missing,
            unreadable or invalid entry. Loading does not contact SKPORT.
        """
        try:
            data = json.loads(self._path(token).read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("schema") != 1:
                return None
            cred, salt = data.get("cred"), data.get("salt")
            if not isinstance(cred, str) or not cred or not isinstance(salt, str) or not salt:
                return None
            created = float(data["created_at"])
            refreshed = float(data["refreshed_at"])
            generation = int(data.get("generation", 0))
            if (
                not all(math.isfinite(value) and value > 0 for value in (created, refreshed))
                or generation < 0
            ):
                return None
            credential = Credential(
                token=token,
                cred=cred,
                salt=salt,
                user_id=str(data.get("user_id") or ""),
                account_uid=str(data.get("account_uid") or ""),
                created_at=created,
                refreshed_at=refreshed,
                generation=generation,
            )
            credential._renewed_at -= max(0.0, time.time() - refreshed)
            return credential
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def save(self, credential: Credential) -> None:
        """Create the directory as needed and atomically replace one entry.

        Args:
            credential: Account state to save. The token selects the file
                and is omitted from the serialized contents.

        Raises:
            ConfigError: The directory or file could not be written, or
                the entry contains invalid JSON numbers.
        """
        payload = {
            "schema": 1,
            "cred": credential.cred,
            "salt": credential.salt,
            "user_id": credential.user_id,
            "account_uid": credential.account_uid,
            "created_at": credential.created_at,
            "refreshed_at": credential.refreshed_at,
            "generation": credential.generation,
        }
        temporary: str | None = None
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            fd, temporary = tempfile.mkstemp(dir=self.root, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, separators=(",", ":"), allow_nan=False)
            os.replace(temporary, self._path(credential.token))
            temporary = None
        except (OSError, ValueError) as exc:
            raise ConfigError("credential cache could not be written") from exc
        finally:
            if temporary is not None:
                Path(temporary).unlink(missing_ok=True)

    def clear(self, token: str) -> None:
        """Delete an account's saved entry if present.

        Args:
            token: Account token selecting the file in this namespace.
                Any in-memory credential remains unchanged.

        Raises:
            OSError: The file exists but cannot be removed.
        """
        self._path(token).unlink(missing_ok=True)
