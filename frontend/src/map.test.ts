import { placeSigns, signFontSize, type SignBox } from "./map";

const towns = [
  { name: "Erlangen", lat: 49.6, lon: 11.0 },
  { name: "Nürnberg", lat: 49.45, lon: 11.08 },
  { name: "Frankfurt", lat: 50.11, lon: 8.68 },
  { name: "Darmstadt", lat: 49.87, lon: 8.65 },
  { name: "Mainz", lat: 50.0, lon: 8.27 },
  { name: "Aachen", lat: 50.78, lon: 6.08 },
  { name: "Saarbrücken", lat: 49.23, lon: 7.0 },
  { name: "Görlitz", lat: 51.15, lon: 14.99 },
];

const apart = (a: SignBox, b: SignBox) =>
  a.left + a.width <= b.left ||
  b.left + b.width <= a.left ||
  a.top + a.height <= b.top ||
  b.top + b.height <= a.top;

test.each([320, 484, 770])("signs do not overlap or leave a map of %i pixels", (width) => {
  const { boxes, height } = placeSigns(towns, width);
  expect(boxes).toHaveLength(towns.length);
  for (const [i, a] of boxes.entries()) {
    expect(a.left).toBeGreaterThanOrEqual(0);
    expect(a.left + a.width).toBeLessThanOrEqual(width);
    expect(a.top + a.height).toBeLessThanOrEqual(height);
    for (const b of boxes.slice(i + 1)) expect(apart(a, b), `${a.name} / ${b.name}`).toBe(true);
  }
});

test("north is up and east is right", () => {
  const { boxes } = placeSigns(
    [
      { name: "Kiel", lat: 54.32, lon: 10.14 },
      { name: "Ulm", lat: 48.4, lon: 9.99 },
      { name: "Trier", lat: 49.75, lon: 6.64 },
    ],
    484,
  );
  const [kiel, ulm, trier] = boxes as [SignBox, SignBox, SignBox];
  expect(kiel.top).toBeLessThan(ulm.top);
  expect(trier.left).toBeLessThan(ulm.left);
});

// The towns of the trial with 50 programs.
const MANY_TOWNS = (
  [
    ["Aachen", 50.78, 6.08],
    ["München", 48.14, 11.58],
    ["Karlsruhe", 49.01, 8.4],
    ["Stuttgart", 48.78, 9.18],
    ["Berlin", 52.52, 13.4],
    ["Potsdam", 52.39, 13.06],
    ["Hamburg", 53.55, 9.99],
    ["Bremen", 53.08, 8.8],
    ["Oldenburg", 53.14, 8.21],
    ["Osnabrück", 52.28, 8.05],
    ["Hannover", 52.37, 9.73],
    ["Braunschweig", 52.27, 10.53],
    ["Clausthal", 51.81, 10.34],
    ["Göttingen", 51.53, 9.93],
    ["Kiel", 54.32, 10.14],
    ["Lübeck", 53.87, 10.69],
    ["Rostock", 54.09, 12.1],
    ["Magdeburg", 52.13, 11.62],
    ["Halle", 51.48, 11.97],
    ["Leipzig", 51.34, 12.37],
    ["Dresden", 51.05, 13.74],
    ["Chemnitz", 50.83, 12.92],
    ["Jena", 50.93, 11.59],
    ["Ilmenau", 50.69, 10.91],
    ["Cottbus", 51.76, 14.33],
    ["Paderborn", 51.72, 8.75],
    ["Münster", 51.96, 7.63],
    ["Dortmund", 51.51, 7.47],
    ["Bochum", 51.48, 7.22],
    ["Essen", 51.46, 7.01],
    ["Düsseldorf", 51.23, 6.78],
    ["Bonn", 50.73, 7.1],
    ["Siegen", 50.87, 8.02],
    ["Trier", 49.75, 6.64],
    ["Kaiserslautern", 49.44, 7.77],
    ["Mainz", 50.0, 8.27],
    ["Marburg", 50.8, 8.77],
    ["Heidelberg", 49.4, 8.69],
    ["Mannheim", 49.49, 8.47],
    ["Tübingen", 48.52, 9.06],
    ["Freiburg", 47.99, 7.85],
    ["Ulm", 48.4, 9.99],
    ["Augsburg", 48.37, 10.9],
    ["Bamberg", 49.89, 10.89],
    ["Passau", 48.57, 13.46],
    ["Bayreuth", 49.95, 11.58],
    ["Saarbrücken", 49.23, 7.0],
  ] as const
).map(([name, lat, lon]) => ({ name, lat, lon }));

test.each([343, 440, 680])("many signs leave a map of %i pixels visible", (width) => {
  const { boxes, height } = placeSigns(MANY_TOWNS, width, signFontSize(MANY_TOWNS.length, width));
  for (const [i, a] of boxes.entries()) {
    for (const b of boxes.slice(i + 1)) expect(apart(a, b), `${a.name} / ${b.name}`).toBe(true);
  }
  const covered = boxes.reduce((sum, box) => sum + box.width * box.height, 0);
  expect(covered / (width * height)).toBeLessThan(0.35);
});
