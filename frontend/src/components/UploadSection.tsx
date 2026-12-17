import { useState } from "react";

import WeeklyFileHistory from "./WeeklyFileHistory";
import WeeklyUploadCard from "./WeeklyUploadCard";
import { SectionHeader } from "./ui";

export default function UploadSection() {
  const [refreshKey, setRefreshKey] = useState(0);
  return (
    <div>
      <SectionHeader
        eyebrow="Datos"
        title="Cargar semana"
        description="Sube un archivo Excel con dos hojas: PEDIDOS, con una fila por línea de pedido, y CAJA, con un registro por día. El sistema valida, guarda y calcula los predictores de la semana."
      />
      <div className="grid gap-5 lg:grid-cols-2">
        <WeeklyUploadCard onUploaded={() => setRefreshKey((value) => value + 1)} />
        <WeeklyFileHistory key={refreshKey} />
      </div>
    </div>
  );
}
