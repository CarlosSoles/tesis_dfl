# -*- coding: utf-8 -*-
"""Reemplaza la regresión cuantílica por un ajuste exacto (scipy), sin descenso por gradiente."""
from pathlib import Path

p = Path(r"C:\Users\Carlos Ahumada Soles\OneDrive\Documentos\tesis\salvemos la tesis\ejecucicon_tesis\tesis_dfl\src\dfl\models.py")
t = p.read_text(encoding="utf-8")

# quitar la clase anterior si existe
if "class RidgeCuantil:" in t:
    ini = t.index("class RidgeCuantil:")
    fin = t.index("class RidgeCosto:")
    t = t[:ini] + t[fin:]

nueva = '''class RidgeCuantil:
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


'''

t = t.replace("class RidgeCosto:", nueva + "class RidgeCosto:", 1)
p.write_text(t, encoding="utf-8")
print("RidgeCuantil reemplazada por ajuste directo")
