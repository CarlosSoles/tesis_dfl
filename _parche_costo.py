# -*- coding: utf-8 -*-
"""Añade al paquete el modelo sensible al costo (mínimos cuadrados ponderados)."""
from pathlib import Path

p = Path(r"C:\Users\Carlos Ahumada Soles\OneDrive\Documentos\tesis\salvemos la tesis\ejecucicon_tesis\tesis_dfl\src\dfl\models.py")
t = p.read_text(encoding="utf-8")

extra = '''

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
'''

t = t.rstrip() + extra
p.write_text(t, encoding="utf-8")
print("RidgeCosto añadido")
