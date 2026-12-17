import { useState } from "react";

import type { PurchasePlan } from "../api/types";
import PlanDetail from "./PlanDetail";
import PlanGenerator from "./PlanGenerator";
import PlanHistory from "./PlanHistory";
import { SectionHeader } from "./ui";

export default function PlansSection() {
  const [plan, setPlan] = useState<PurchasePlan | null>(null);
  const [historyKey, setHistoryKey] = useState(0);

  function updatePlan(next: PurchasePlan) {
    setPlan(next);
    setHistoryKey((value) => value + 1);
  }

  return (
    <div>
      <SectionHeader
        eyebrow="Decisión"
        title="Plan de compras"
        description="El sistema usa la caja proyectada de t+2 y las órdenes de esa misma semana para proponer qué pagar con caja, financiar o postergar. Puedes revisar, ajustar y decidir."
      />
      <div className="grid gap-5 lg:grid-cols-2">
        <PlanGenerator onGenerated={updatePlan} />
        <PlanHistory refreshKey={historyKey} onSelect={setPlan} />
      </div>
      {plan ? (
        <div className="mt-5">
          <PlanDetail plan={plan} onPlanChange={updatePlan} />
        </div>
      ) : null}
    </div>
  );
}
