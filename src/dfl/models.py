# -*- coding: utf-8 -*-
"""Predictor de caja: dos criterios de entrenamiento.

MSE -> solución cerrada ridge (esquema convencional).
DFL -> se parte de la solución ridge y se ajusta con el gradiente del costo de la
       decisión (precio sombra de la restricción de caja). La regularización no
       se vuelve a imponer en el descenso: el punto de partida ya la incorpora,
       de modo que el ajuste no puede degenerar en una contracción de coeficientes.

Los dos modelos comparten arquitectura, predictores, intercepto y punto de
partida; solo cambia la función que gobierna el ajuste.
"""
from __future__ import annotations

import numpy as np

from .costs import tasa_factoring
from .optimizer import plan_relajado_rapido


class Escalador:
    """Estandarización con media y desviación del conjunto de entrenamiento."""

    def fit(self, X):
        X = np.asarray(X, dtype=float)
        self.media = X.mean(axis=0)
        self.desv = X.std(axis=0)
        self.desv[self.desv == 0] = 1.0
        return self

    def transform(self, X):
        return (np.asarray(X, dtype=float) - self.media) / self.desv

    def fit_transform(self, X):
        return self.fit(X).transform(X)


class RidgeMSE:
    """Regresión ridge por mínimos cuadrados penalizados (solución cerrada)."""

    def __init__(self, alpha=1.0):
        self.alpha = float(alpha)

    def fit(self, Z, y):
        Z = np.asarray(Z, dtype=float)
        y = np.asarray(y, dtype=float)
        self.media_y = float(y.mean())
        yc = y - self.media_y
        p = Z.shape[1]
        A = Z.T @ Z + self.alpha * np.eye(p)
        self.beta = np.linalg.solve(A, Z.T @ yc)
        return self

    def predict(self, Z):
        return np.asarray(Z, dtype=float) @ self.beta + self.media_y


class RidgeDFL:
    """Ajuste guiado por el costo del plan, desde la solución ridge."""

    def __init__(self, learning_rate=0.05, epocas=80, semilla=42):
        self.lr = float(learning_rate)
        self.epocas = int(epocas)
        self.semilla = semilla
        self.historial: list[float] = []
        self.tasa = tasa_factoring()

    def fit(self, Z, y, instancias, inicial, media_y=None):
        Z = np.asarray(Z, dtype=float)
        n, p = Z.shape
        rng = np.random.default_rng(self.semilla)
        self.beta = np.asarray(inicial, dtype=float).copy()
        self.media_y = float(np.mean(y)) if media_y is None else float(media_y)
        self.b0 = self.media_y

        m = np.zeros(p)
        v = np.zeros(p)
        mb = vb = 0.0
        b1, b2, eps = 0.9, 0.999, 1e-8

        for epoca in range(1, self.epocas + 1):
            perdida = 0.0
            for idx in rng.permutation(n):
                z = Z[idx]
                inst = instancias[idx]
                b_hat = float(z @ self.beta + self.b0)
                plan = plan_relajado_rapido(inst["utilidad"], inst["costo"], max(b_hat, 0.0))
                exceso = max(0.0, plan["gasto"] - inst["caja_real"])
                perdida += -plan["valor"] + self.tasa * exceso

                dl_db = -plan["sombra"] + (self.tasa if exceso > 0 else 0.0)
                grad = dl_db * z

                m = b1 * m + (1 - b1) * grad
                v = b2 * v + (1 - b2) * grad ** 2
                self.beta -= self.lr * (m / (1 - b1 ** epoca)) / (
                    np.sqrt(v / (1 - b2 ** epoca)) + eps)

                mb = b1 * mb + (1 - b1) * dl_db
                vb = b2 * vb + (1 - b2) * dl_db ** 2
                self.b0 -= self.lr * (mb / (1 - b1 ** epoca)) / (
                    np.sqrt(vb / (1 - b2 ** epoca)) + eps)
            self.historial.append(perdida / n)
        return self

    def predict(self, Z):
        return np.asarray(Z, dtype=float) @ self.beta + self.b0


class RidgeCuantil:
    """Regresión ridge con pérdida pinball, resuelta por optimización directa.

    Minimiza la pérdida asimétrica de la regresión cuantílica más la penalización
    L2. Se resuelve con L-BFGS-B partiendo de la solución de mínimos cuadrados,
    de modo que el resultado es determinista y no depende de una tasa de
    aprendizaje.
    """

    def __init__(self, quantile=0.5, alpha=1.0):
        self.q = float(quantile)
        self.alpha = float(alpha)

    def fit(self, Z, y):
        from scipy.optimize import minimize

        Z = np.asarray(Z, dtype=float)
        y = np.asarray(y, dtype=float)
        escala = float(np.std(y)) or 1.0
        yn = y / escala

        # punto de partida: solución de mínimos cuadrados
        p = Z.shape[1]
        A = Z.T @ Z + self.alpha * np.eye(p)
        beta0 = np.linalg.solve(A, Z.T @ (yn - yn.mean()))
        x0 = np.concatenate([[yn.mean()], beta0])

        def perdida(theta):
            b0, beta = theta[0], theta[1:]
            r = yn - (Z @ beta + b0)
            pinball = np.sum(np.where(r >= 0, self.q * r, (self.q - 1) * r))
            return pinball + 0.5 * self.alpha * np.sum(beta ** 2)

        def gradiente(theta):
            b0, beta = theta[0], theta[1:]
            r = yn - (Z @ beta + b0)
            g = np.where(r >= 0, self.q, self.q - 1)
            return np.concatenate([[-g.sum()], -Z.T @ g + self.alpha * beta])

        res = minimize(perdida, x0, jac=gradiente, method="L-BFGS-B",
                       options={"maxiter": 2000, "ftol": 1e-12})
        self.b0 = float(res.x[0] * escala)
        self.beta = res.x[1:] * escala
        self.convergio = bool(res.success)
        self.iteraciones = int(res.nit)
        return self

    def predict(self, Z):
        return np.asarray(Z, dtype=float) @ self.beta + self.b0


class RidgeCosto:
    """Ridge entrenada con mínimos cuadrados ponderados por el costo del error.

    Cuando subestimar cuesta más que sobreestimar, el error debe pesar distinto
    según su signo. Se estiman los pesos relativos con la curva de sensibilidad
    del sobrecosto al nivel de caja y se itera: se ajusta, se recalculan los
    residuos y se vuelve a ponderar (mínimos cuadrados reponderados).
    """

    def __init__(self, c_under=1.0, c_over=1.0, alpha=1.0, iteraciones=6):
        self.c_under = float(c_under)
        self.c_over = float(c_over)
        self.alpha = float(alpha)
        self.iteraciones = int(iteraciones)

    def fit(self, Z, y):
        Z = np.asarray(Z, dtype=float)
        y = np.asarray(y, dtype=float)
        self.media_y = float(y.mean())
        yc = y - self.media_y
        p = Z.shape[1]
        w = np.ones(len(y))
        beta = np.zeros(p)
        for _ in range(self.iteraciones):
            sw = np.sqrt(w)
            Zw = Z * sw[:, None]
            yw = yc * sw
            A = Zw.T @ Zw + self.alpha * np.eye(p)
            beta = np.linalg.solve(A, Zw.T @ yw)
            residuo = yc - Z @ beta
            w = np.where(residuo > 0, self.c_under, self.c_over)
            w = w / w.mean()
        self.beta = beta
        return self

    def predict(self, Z):
        return np.asarray(Z, dtype=float) @ self.beta + self.media_y
