import { useState } from "react";
import type { InspectionPoint } from "./plot";

export default function Inspector({ points }: { points: InspectionPoint[] }) {
  const [selection, setSelection] = useState(0);
  const index = Math.min(selection, points.length - 1);
  const point = points[index];
  const description = `${point.date} UTC · A: ${point.labels[0]} · B: ${point.labels[1]}`;
  return (
    <div className="index-inspector">
      <div className="index-guide" aria-hidden="true">
        <span style={{ left: point.x + "%" }} />
      </div>
      <input type="range" aria-label="Inspect daily index points" aria-valuetext={description}
        min={0} max={points.length - 1} value={index}
        onChange={event => setSelection(event.currentTarget.valueAsNumber)} />
      <output className="tabular-figures">{description}</output>
    </div>
  );
}
