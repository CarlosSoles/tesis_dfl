import { useState } from "react";

import PredictionCard from "./PredictionCard";
import PredictionHistory from "./PredictionHistory";
import { SectionHeader } from "./ui";

export default function PredictionSection() {
  const [refreshKey, setRefreshKey] = useState(0);
  return (
    <div>
      <SectionHeader
        eyebrow="Modelo"
        title="Predecir caja"
        description="El modelo DFL-calibración estima la caja al inicio de la semana t+2. La semana que ingresas es la semana t, la de los predictores."
      />
      <div className="grid gap-5 lg:grid-cols-2">
        <PredictionCard onPredicted={() => setRefreshKey((value) => value + 1)} />
        <PredictionHistory key={refreshKey} />
      </div>
    </div>
  );
}
