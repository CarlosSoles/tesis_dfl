from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.core.config import get_settings
from app.ml.feature_schema import PREDICTORAS


class ModelLoadError(Exception):
    pass


class ModelInputError(Exception):
    pass


@dataclass(frozen=True)
class ModelArtifact:
    model_id: str
    version: int
    target: str
    features: tuple[str, ...]
    scaler_mean: tuple[float, ...]
    scaler_std: tuple[float, ...]
    beta: tuple[float, ...]
    intercept: float
    delta: float
    alpha: float
    trained_until: str | None
    validation_total_cost: float | None
    checksum: str


class ModelService:
    def __init__(self, artifact: ModelArtifact) -> None:
        self.artifact = artifact

    @classmethod
    def from_path(cls, path: str | Path) -> ModelService:
        artifact_path = Path(path)
        if not artifact_path.exists():
            raise ModelLoadError(f"No se encontró el modelo en {artifact_path}")
        try:
            data = json.loads(artifact_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelLoadError(f"No se pudo leer el modelo: {exc}") from exc

        checksum = str(data.pop("checksum", ""))
        canonical = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
        if checksum != hashlib.sha256(canonical).hexdigest():
            raise ModelLoadError("El checksum del modelo no coincide.")

        features = tuple(data.get("features", []))
        if features != PREDICTORAS:
            raise ModelLoadError("Las variables del modelo no coinciden con el contrato.")

        artifact = ModelArtifact(
            model_id=str(data["model_id"]),
            version=int(data["version"]),
            target=str(data["target"]),
            features=features,
            scaler_mean=tuple(float(value) for value in data["scaler_mean"]),
            scaler_std=tuple(float(value) for value in data["scaler_std"]),
            beta=tuple(float(value) for value in data["beta"]),
            intercept=float(data["intercept"]),
            delta=float(data["delta"]),
            alpha=float(data["alpha"]),
            trained_until=data.get("trained_until"),
            validation_total_cost=data.get("validation_total_cost"),
            checksum=checksum,
        )
        return cls(artifact)

    def predict(self, features: dict[str, float | int | None]) -> float:
        missing = [feature for feature in self.artifact.features if features.get(feature) is None]
        if missing:
            raise ModelInputError(f"Faltan variables para predecir: {', '.join(missing)}")
        values = np.array(
            [float(features[feature]) for feature in self.artifact.features],
            dtype=float,
        )
        mean = np.array(self.artifact.scaler_mean, dtype=float)
        std = np.array(self.artifact.scaler_std, dtype=float)
        beta = np.array(self.artifact.beta, dtype=float)
        scaled = (values - mean) / std
        return float(scaled @ beta + self.artifact.intercept + self.artifact.delta)


@lru_cache
def get_model_service_for_path(path: str) -> ModelService:
    return ModelService.from_path(path)


@lru_cache
def get_model_service() -> ModelService:
    return get_model_service_for_path(get_settings().model_path)
