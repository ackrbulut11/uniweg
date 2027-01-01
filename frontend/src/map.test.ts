import { placeSigns, type SignBox } from "./map";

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
