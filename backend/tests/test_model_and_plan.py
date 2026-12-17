import numpy as np
import pytest

from app.ml.decision_costs import evaluar_acciones, evaluar_plan
from app.ml.model_service import get_model_service
from app.ml.optimizer import resolver_mochila


def test_model_artifact_contract() -> None:
    model = get_model_service()
    assert len(model.artifact.features) == 18
    assert model.artifact.delta == pytest.approx(136108.67440967582)
    assert model.artifact.alpha == 100.0


def test_knapsack_respects_capacity() -> None:
    result = resolver_mochila(
        np.array([10.0, 20.0]),
        np.array([5.0, 10.0]),
        capacidad=10.0,
    )
    assert result["gasto"] <= 10.0
    assert result["valor"] <= 20.0


def test_plan_cost_separates_actions() -> None:
    result = evaluar_plan(
        np.array([100.0, 50.0]),
        np.array([100.0, 100.0]),
        np.array([150.0, 200.0]),
        np.array([1.0, 0.0]),
        caja_disponible=100.0,
    )
    assert result["actions"] == ["comprar", "financiar"]
    assert result["margen_no_realizado"] == 50.0
    assert result["sobrecosto"] > 0


def test_explicit_actions_recalculate_cost() -> None:
    result = evaluar_acciones(
        np.array([100.0, 50.0]),
        np.array([100.0, 100.0]),
        np.array([150.0, 200.0]),
        ["comprar", "postergar"],
        caja_disponible=100.0,
    )
    assert result["sobrecosto"] == pytest.approx(3.5)
    assert result["margen_no_realizado"] == 50.0
    assert result["costo_total"] == pytest.approx(53.5)
    assert result["nivel_atencion"] == pytest.approx(150 / 350)
