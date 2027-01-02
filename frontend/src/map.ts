// Places the town signs on the map: near the point of the town, but never over
// another sign. A line leads from the sign to the point.

export interface Town {
  name: string;
  lat: number;
  lon: number;
}

export interface SignBox {
  name: string;
  left: number;
  top: number;
  width: number;
  height: number;
  town: [x: number, y: number];
}

// Rough outline of Germany as [lon, lat]. A background, not a survey.
const OUTLINE: [number, number][] = [
  [8.6, 54.9], [9.4, 54.82], [10, 54.6], [10.1, 54.42], [10.9, 54.38], [11.1, 54.2],
  [10.8, 53.97], [11.5, 54.05], [12.1, 54.2], [12.5, 54.48], [13.4, 54.66], [13.7, 54.3],
  [14.2, 53.92], [14.4, 53.3], [14.15, 52.85], [14.63, 52.55], [14.55, 52.3], [14.75, 52.05],
  [14.6, 51.8], [15.03, 51.3], [14.8, 50.87], [14.3, 51.03], [13.5, 50.68], [12.9, 50.42],
  [12.3, 50.2], [12.1, 50.3], [12.5, 49.95], [12.4, 49.75], [12.9, 49.33], [13.8, 48.78],
  [13.75, 48.55], [13.4, 48.37], [12.8, 48.15], [13, 47.85], [13, 47.5], [12.2, 47.66],
  [11.4, 47.47], [10.9, 47.5], [10.4, 47.57], [10.2, 47.3], [9.9, 47.55], [9.2, 47.65],
  [8.5, 47.65], [7.6, 47.58], [7.57, 48.1], [7.8, 48.5], [8.2, 48.98], [7.4, 49.18],
  [6.7, 49.17], [6.4, 49.47], [6.5, 49.8], [6.1, 50.1], [6.25, 50.5], [6, 50.75],
  [6.1, 51.2], [6, 51.82], [6.75, 51.92], [7.05, 52.3], [7.05, 52.65], [7.2, 53.0],
  [7.2, 53.25], [7.05, 53.55], [8, 53.72], [8.3, 53.5], [8.55, 53.88], [9, 53.9],
  [8.85, 54.25], [8.6, 54.35], [8.95, 54.55],
];

const WEST = 5.75;
const EAST = 15.15;
const NORTH = 55.05;
const SOUTH = 47.2;
const SHRINK = 0.6266; // a degree of longitude is shorter than one of latitude (cos 51.2°)
const GAP = 3;
const STEPS = 15; // places tried in each direction
const ROUNDS = 4;
const MANY = 20; // from here on the signs would hide the map, so they get smaller

/** The size of the names, small enough that the map stays visible behind them. */
export function signFontSize(towns: number, width: number): number {
  const [phone, side, large] = towns > MANY ? [12, 13, 15] : [15, 17, 21];
  return width < 400 ? phone! : width < 600 ? side! : large!;
}

/** The function that turns coordinates into pixels, for a map of this width. */
function projection(width: number) {
  const scale = width / ((EAST - WEST) * SHRINK);
  return {
    height: Math.round((NORTH - SOUTH) * scale),
    point: (lat: number, lon: number): [number, number] => [
      (lon - WEST) * SHRINK * scale,
      (NORTH - lat) * scale,
    ],
  };
}

export function outlinePath(width: number): string {
  const { point } = projection(width);
  return `M${OUTLINE.map(([lon, lat]) => point(lat, lon).map(Math.round).join(" ")).join("L")}Z`;
}

export const townPoint = (town: Town, width: number) => projection(width).point(town.lat, town.lon);

export function placeSigns(
  towns: Town[],
  width: number,
  fontSize = 17,
): { boxes: SignBox[]; height: number } {
  const { height, point } = projection(width);
  // x and y are the middle of the sign.
  const signs = towns.map((town) => ({
    name: town.name,
    town: point(town.lat, town.lon),
    x: -width, // not placed yet
    y: -height,
    width: (town.name.length * 0.47 + 0.8) * fontSize + 8,
    height: fontSize + 6,
  }));
  type Sign = (typeof signs)[number];

  const isFree = (sign: Sign, x: number, y: number) =>
    signs.every(
      (other) =>
        other === sign ||
        Math.abs(other.x - x) >= (other.width + sign.width) / 2 + GAP ||
        Math.abs(other.y - y) >= (other.height + sign.height) / 2 + GAP,
    );

  /** Lower is better: near the own point, if possible above it, and no point covered. */
  function cost(sign: Sign, x: number, y: number) {
    const [townX, townY] = sign.town;
    const dx = Math.abs(townX - x);
    const dy = Math.abs(townY - y);
    const line = Math.hypot(Math.max(dx - sign.width / 2, 0), Math.max(dy - sign.height / 2, 0));
    let total = line + dx / 4 + (y > townY ? 4 : 0);
    for (const { town } of signs) {
      const isCovered =
        Math.abs(town[0] - x) < sign.width / 2 + GAP && Math.abs(town[1] - y) < sign.height / 2 + GAP;
      if (isCovered) total += 60;
    }
    return total;
  }

  function place(sign: Sign) {
    const { town, width: w, height: h } = sign;
    let best = { x: town[0], y: town[1], cost: Infinity };
    // Look further away only if there is no free place nearby.
    for (let reach = 60; best.cost === Infinity && reach < 2 * height; reach *= 2) {
      for (let dx = -reach; dx <= reach; dx += reach / STEPS) {
        for (let dy = -reach; dy <= reach; dy += reach / STEPS) {
          const x = Math.min(Math.max(town[0] + dx, w / 2), width - w / 2);
          const y = Math.min(Math.max(town[1] + dy, h / 2), height - h / 2);
          const own = cost(sign, x, y);
          if (own < best.cost && isFree(sign, x, y)) best = { x, y, cost: own };
        }
      }
    }
    sign.x = best.x;
    sign.y = best.y;
  }

  // From the second round on a sign can use the gaps the others left.
  for (let round = 0; round < ROUNDS; round++) signs.forEach(place);

  return {
    height,
    boxes: signs.map((sign) => ({
      name: sign.name,
      town: sign.town,
      left: sign.x - sign.width / 2,
      top: sign.y - sign.height / 2,
      width: sign.width,
      height: sign.height,
    })),
  };
}
