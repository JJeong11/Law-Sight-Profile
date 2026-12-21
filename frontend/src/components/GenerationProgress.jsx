import { useEffect, useState } from 'react';
import './GenerationProgress.css';

const STAGE_THRESHOLDS_SEC = [0, 5, 15, 30];
const MAX_PERCENT = 92;
const CURVE_TAU_SEC = 20;
const TICK_MS = 200;

export default function GenerationProgress({ stages }) {
  const [elapsedMs, setElapsedMs] = useState(0);

  useEffect(() => {
    const startedAt = Date.now();
    const intervalId = setInterval(() => {
      setElapsedMs(Date.now() - startedAt);
    }, TICK_MS);
    return () => clearInterval(intervalId);
  }, []);

  const elapsedSec = elapsedMs / 1000;
  const percent = MAX_PERCENT * (1 - Math.exp(-elapsedSec / CURVE_TAU_SEC));
  const stageIndex = STAGE_THRESHOLDS_SEC.filter((threshold) => elapsedSec >= threshold).length - 1;

  return (
    <div className="gen-progress">
      <div className="gen-progress-track">
        <div className="gen-progress-fill" style={{ width: `${percent}%` }} />
      </div>
      <p className="gen-progress-label">{stages[stageIndex]}</p>
    </div>
  );
}
