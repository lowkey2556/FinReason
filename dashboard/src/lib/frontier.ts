import type { SystemId } from "./types";

export interface FrontierPoint {
  id: SystemId;
  x: number;
  y: number;
}

/** Systems not dominated by any other (lower-or-equal x and higher-or-equal y). */
export function frontier(points: FrontierPoint[]): Set<SystemId> {
  return new Set(
    points
      .filter((p) => !points.some((q) => q !== p && q.x <= p.x && q.y >= p.y && (q.x < p.x || q.y > p.y)))
      .map((p) => p.id),
  );
}
