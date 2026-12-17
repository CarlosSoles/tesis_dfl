from __future__ import annotations

import argparse
from pathlib import Path

from app.db.session import get_session
from app.services.model_registry_service import register_model


def main() -> None:
    parser = argparse.ArgumentParser(description="Registra un artefacto de modelo.")
    parser.add_argument(
        "--path",
        type=Path,
        default=Path("models/caja_dfl_v1.json"),
    )
    parser.add_argument("--activate", action="store_true")
    args = parser.parse_args()

    with get_session() as session:
        record = register_model(session, args.path, activate=args.activate)
    print(f"Modelo registrado: {record.model_id} v{record.version} " f"activo={record.is_active}")


if __name__ == "__main__":
    main()
