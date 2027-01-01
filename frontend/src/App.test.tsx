import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { App } from "./App";
import type { ProgramResult, ReviewItem } from "./api";
import { catalog } from "./fixtures";

const program: ProgramResult = {
  program_id: "p",
  university: "ÖRNEK Üniversitesi",
  program: "Informatik",
  is_example: true,
  status: "unclear",
  reason: "Toplam AKTS: Kontrol edilmedi.",
  deadline: { date: "2026-06-15", is_estimate: true },
  area_match: null,
  checks: [
    {
      field: "total_ects",
      label: "Toplam AKTS",
      status: "unclear",
      reason: "Kontrol edilmedi.",
      value_text: "En az 180 AKTS",
      review_status: "pending",
      alternative_group: null,
      evidence: { quote: "180 ECTS", url: "https://example.org/x", checked_at: "2027-01-01" },
    },
  ],
};

const item: ReviewItem = {
  requirement_id: 7,
  program_id: "p",
  university: "ÖRNEK Üniversitesi",
  program: "Informatik",
  is_example: true,
  label: "Almanca",
  value_text: "DSH-2",
  quote: "DSH-2",
  url: "https://example.org/x",
  checked_at: "2027-01-01",
  note: null,
  alternatives: ["İngilizce"],
  review_status: "pending",
};

/** Answers each path with fixed data and records what was sent. */
function open(path: string, responses: Record<string, unknown>) {
  const sent: [string, unknown][] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit) => {
    sent.push([url, init.body && JSON.parse(String(init.body))]);
    const body = ({ "/api/catalog": catalog, ...responses } as Record<string, unknown>)[url];
    return body === undefined
      ? new Response(null, { status: 204 })
      : new Response(JSON.stringify(body));
  });
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
  return sent;
}

test("results show the status in words, the estimate and the evidence", async () => {
  open("/sonuclar", { "/api/rank": { german_grade: null, programs: [program] } });
  expect((await screen.findAllByText("Belirsiz")).length).toBeGreaterThan(0);
  const main = within(screen.getByRole("main"));
  expect(main.getByText(/15 Haziran 2026 \(tahmini\)/)).toBeTruthy();
  expect(main.getByText(/kontrol edilmedi\)/)).toBeTruthy();
  expect(main.getByText("ÖRNEK")).toBeTruthy();
  expect(main.getByText(/Son kararı üniversite verir/)).toBeTruthy();
  expect(main.getByText("“180 ECTS”")).toBeTruthy();
  expect(main.getByRole("link", { name: "example.org/x" }).getAttribute("href")).toBe(
    "https://example.org/x",
  );
  expect(main.getByText(/Kontrol tarihi: 1 Ocak 2027/)).toBeTruthy();
});

test.each([
  ["Henüz girilmedi", "absent", /Son başvuru: henüz girilmedi/],
  ["Sürekli başvuru", "approved", /Son başvuru: sürekli başvuru/],
] as const)("a missing deadline is explained: %s", async (value_text, review_status, expected) => {
  const check = {
    ...program.checks[0],
    field: "application_deadline",
    value_text,
    review_status,
    evidence: null,
  };
  const programs = [{ ...program, deadline: null, checks: [check] }];
  open("/sonuclar", { "/api/rank": { german_grade: null, programs } });
  expect((await screen.findAllByText(expected)).length).toBeGreaterThan(0);
});

test("a degree without programs says so", async () => {
  localStorage.setItem("uniweg.profile", JSON.stringify({ degree: "doctorate" }));
  open("/sonuclar", { "/api/rank": { german_grade: null, programs: [] } });
  expect(await screen.findByText(/Doktora için henüz program yok/)).toBeTruthy();
});

test("an answer without a source reads 'bulamadım'", async () => {
  open("/soru", {
    "/api/ask": { found: false, answer: null, fake_model: false, passages: [] },
  });
  await userEvent.type(await screen.findByLabelText("Sorun"), "Burs var mı?");
  await userEvent.click(screen.getByRole("button", { name: "Sor" }));
  expect(await screen.findByText(/bulamadım\./)).toBeTruthy();
});

test("approving sends the decision and shows the new status", async () => {
  const sent = open("/onay", { "/api/review": [item] });
  expect(await screen.findByText(/VEYA şartı/)).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Onayla" }));
  expect(sent).toContainEqual(["/api/review/7", { review_status: "approved" }]);
  expect((await screen.findByRole("status")).textContent).toContain("Onaylandı");
});

test("the profile survives a reload", async () => {
  open("/", {});
  await userEvent.click(await screen.findByLabelText(/Doktora/));
  expect(JSON.parse(localStorage.getItem("uniweg.profile")!).degree).toBe("doctorate");
  expect(screen.getByText("Araştırma")).toBeTruthy();
});
