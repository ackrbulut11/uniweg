import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { App } from "./App";
import type { ProgramResult, ReviewItem, Status } from "./api";
import { catalog } from "./fixtures";
import { Source } from "./ui";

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
      note: "Ek dersle tamamlanabilir.",
      review_status: "pending",
      alternative_group: null,
      evidence: {
        quote: "180 ECTS",
        url: "https://example.org/x",
        checked_at: "2027-01-01",
        more: [{ quote: "mind. 6 Semester", url: "https://example.org/y" }],
      },
    },
  ],
};

const item: ReviewItem = {
  requirement_id: 7,
  program_id: "p",
  university: "ÖRNEK Üniversitesi",
  program: "Informatik",
  is_example: true,
  field: "german",
  label: "Almanca",
  hint: "DSH-2 | gerekmiyor",
  value_text: "DSH-2",
  quote: "DSH-2",
  url: "https://example.org/x",
  more_evidence: [],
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
  expect(main.getByText("“mind. 6 Semester”")).toBeTruthy();
  expect(main.getByRole("link", { name: "example.org/x" }).getAttribute("href")).toBe(
    "https://example.org/x",
  );
  expect(main.getAllByText(/Kontrol tarihi: 1 Ocak 2027/)).toHaveLength(2);
  expect(main.getByText("Not: Ek dersle tamamlanabilir.")).toBeTruthy();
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
    "/api/ask": { found: false, answer: null, fake_model: false, removed_claims: 0, conflicts: [], passages: [] },
  });
  await userEvent.type(await screen.findByLabelText("Sorun"), "Burs var mı?");
  await userEvent.click(screen.getByRole("button", { name: "Sor" }));
  expect(await screen.findByText(/bulamadım\./)).toBeTruthy();
});

test("a passage names its section and opens the right page of the PDF", async () => {
  const passage = {
    number: 1,
    content: "- eins\n- zwei\n\n| Fach | Frist |\n| --- | --- |\n| KI | 15. Juli |\n\n| --- |",
    heading: "Zulassung > § 4 Zugang,",
    page: 7,
    url: "https://example.org/po.pdf",
    university: "Uni A",
    program: "KI",
    is_example: false,
    fetched_at: "2027-01-01T10:00:00Z",
    cited: true,
  };
  open("/soru", {
    "/api/ask": { found: true, answer: "15 Temmuz. [1]", fake_model: false, removed_claims: 0, conflicts: [], passages: [passage] },
  });
  await userEvent.type(await screen.findByLabelText("Sorun"), "Son gün?");
  await userEvent.click(screen.getByRole("button", { name: "Sor" }));
  expect(await screen.findByText(/Zulassung > § 4 Zugang, sayfa 7/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "example.org/po.pdf" }).getAttribute("href")).toBe(
    "https://example.org/po.pdf#page=7",
  );
  // A table is shown as a table, not as text with vertical bars.
  expect(screen.getByRole("columnheader", { name: "Frist" })).toBeTruthy();
  expect(screen.getByRole("cell", { name: "15. Juli" })).toBeTruthy();
  expect(screen.queryByText(/---/)).toBeNull();
  // List items stay on their own lines.
  expect(screen.getByText(/eins/).textContent).toContain("- eins\n- zwei");
});

test("a value that was not checked for more than 30 days says so", () => {
  const daysAgo = (days: number) => new Date(Date.now() - days * 86_400_000).toISOString();
  const source = (days: number) => (
    <Source quote="180 ECTS" url="https://example.org" date={daysAgo(days)} />
  );
  const { rerender } = render(source(29));
  expect(screen.queryByText(/tekrar kontrol et/)).toBeNull();
  rerender(source(31));
  expect(screen.getByText(/30 günden eski, resmi sayfadan tekrar kontrol et/)).toBeTruthy();
});

test("approved value, contradiction and removed lines are explained in words", async () => {
  const source = {
    page: null,
    university: "Uni A",
    program: "KI",
    is_example: false,
    fetched_at: "2027-01-01",
  };
  const passages = [
    {
      ...source,
      number: 1,
      cited: true,
      heading: "AB dışı öğrenci ücreti",
      value_text: "Ücretsiz",
      content: "keine Studiengebühren",
      url: "https://example.org/a",
    },
    {
      ...source,
      number: 2,
      cited: false,
      heading: "Kosten",
      value_text: null,
      content: "Die Studiengebühren betragen 900 Euro. Mehr Text.",
      url: "https://example.org/b",
    },
  ];
  const conflicts = [
    {
      program: "Uni A, KI",
      label: "AB dışı öğrenci ücreti",
      approved: "Ücretsiz",
      passage: 2,
      sentence: "Die Studiengebühren betragen 900 Euro.",
    },
  ];
  open("/soru", {
    "/api/ask": {
      found: true,
      answer: "Ücretsiz. [1]",
      fake_model: false,
      removed_claims: 1,
      conflicts,
      passages,
    },
  });
  await userEvent.type(await screen.findByLabelText("Sorun"), "Ücret?");
  await userEvent.click(screen.getByRole("button", { name: "Sor" }));
  expect(await screen.findByText("Onaylı değer: Ücretsiz")).toBeTruthy();
  const warning = screen.getByRole("heading", { name: "Kaynaklar farklı söylüyor olabilir" });
  expect(warning.parentElement!.textContent).toMatch(/Ücretsiz.*900 Euro.*\[2\]/s);
  expect(screen.getByText(/1 cümle çıkarıldı/)).toBeTruthy();
  // The passage that disagrees is listed openly, not in the folded part.
  expect(screen.getByText(/Mehr Text/).closest("details")).toBeNull();
});

test("approving sends the decision and shows the new status", async () => {
  const sent = open("/onay", { "/api/review": [item] });
  expect(await screen.findByText(/VEYA şartı/)).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Onayla" }));
  expect(sent).toContainEqual(["/api/review/7", { review_status: "approved" }]);
  expect((await screen.findByRole("status")).textContent).toContain("Onaylandı");
});

test("a wrong value can be corrected with a new quote", async () => {
  const sent = open("/onay", { "/api/review": [item] });
  await userEvent.click(await screen.findByText("Değeri düzelt"));
  await userEvent.type(screen.getByLabelText(/Doğru değer/), "DSH-3");
  const quote = screen.getByLabelText(/Alıntı/);
  await userEvent.clear(quote);
  await userEvent.type(quote, "Niveau DSH-3");
  await userEvent.click(screen.getByRole("button", { name: "Kaydet ve onayla" }));
  expect(sent).toContainEqual([
    "/api/review/p/german/correction",
    { value: "DSH-3", quote: "Niveau DSH-3", separate: false },
  ]);
  // The list is loaded again, because the corrected value is a new record.
  expect(sent.filter(([url]) => url === "/api/review")).toHaveLength(2);
});

test("a value that failed the checks is not described as absent", async () => {
  const failed = {
    ...item,
    quote: null,
    url: null,
    value_text: "Yoruma açık",
    note: "Değer alınmadı: alıntı kaynak metinde yok.",
    review_status: "rejected",
  };
  open("/onay", { "/api/review": [failed] });
  expect(await screen.findByText(/Değer alınmadı/)).toBeTruthy();
  expect(screen.queryByText(/“kaynakta yok” kesinleşir/)).toBeNull();
});

test("the profile survives a reload", async () => {
  open("/", {});
  await userEvent.click(await screen.findByLabelText(/Doktora/));
  expect(JSON.parse(localStorage.getItem("uniweg.profile")!).degree).toBe("doctorate");
  expect(screen.getByText("Araştırma")).toBeTruthy();
});

test("the list names the university first and counts the requirements", async () => {
  const check = (label: string, status: Status) => ({
    ...program.checks[0],
    field: label,
    label,
    status,
  });
  const reason = "Almanca: Çok uzun bir açıklama.";
  const programs: ProgramResult[] = [
    {
      ...program,
      reason,
      checks: [check("İngilizce", "met"), check("Almanca", "unclear"), check("Ek sınav", "unclear")],
    },
    {
      ...program,
      program_id: "q",
      university: "Uni B",
      status: "missing",
      checks: [check("Ücret", "met"), check("En düşük not", "unclear"), check("Almanca", "missing")],
    },
    {
      ...program,
      program_id: "r",
      university: "Uni C",
      status: "met",
      checks: [check("Almanca", "met")],
    },
    { ...program, program_id: "s", university: "Uni D", reason: "Henüz şart yok.", checks: [] },
  ];
  open("/sonuclar", { "/api/rank": { german_grade: null, programs } });

  const rows = (await screen.findAllByRole("button"))
    .filter((button) => button.classList.contains("row"))
    .map((row) => row.textContent);
  const same = "Informatik. Son başvuru 15 Haziran 2026 (tahmini).";
  // The order of the server stays, and no row repeats the long reason.
  expect(rows).toEqual([
    `ÖRNEK ÜniversitesiBelirsiz${same}1 tutuyor, 2 belirsiz: Almanca vb.`,
    `Uni BEksik${same}1 tutuyor, 1 belirsiz, 1 eksik: Almanca.`,
    `Uni CTutuyor${same}1 tutuyor.`,
    `Uni DBelirsiz${same}Henüz şart yok.`,
  ]);

  const main = within(screen.getByRole("main"));
  expect(main.getByRole("heading", { name: "ÖRNEK Üniversitesi Informatik" })).toBeTruthy();
  expect(main.getByText(new RegExp(reason))).toBeTruthy();
});

test.each([
  ["phone", true],
  ["desktop", false],
])("on a %s, selecting a program leads to the detail if it is below", async (_, isPhone) => {
  vi.stubGlobal("matchMedia", () => ({ matches: isPhone }));
  const scrolledTo: Element[] = [];
  Element.prototype.scrollIntoView = function () {
    scrolledTo.push(this);
  };
  const programs = [program, { ...program, program_id: "q", university: "Uni B" }];
  open("/sonuclar", { "/api/rank": { german_grade: null, programs } });

  const row = await screen.findByRole("button", { name: /Uni B/ });
  await userEvent.click(row);
  await new Promise(requestAnimationFrame);
  const heading = screen.getByRole("heading", { name: "Uni B Informatik" });
  expect(document.activeElement).toBe(isPhone ? heading : row);
  expect(scrolledTo).toEqual(isPhone ? [screen.getByRole("main")] : []);

  // The way back leads to the same row.
  await userEvent.click(screen.getByRole("button", { name: "Listeye dön" }));
  expect(document.activeElement).toBe(row);
});

test("approved values are hidden until asked for, a fresh decision stays visible", async () => {
  const done: ReviewItem = {
    ...item,
    requirement_id: 8,
    label: "Ek sınav",
    review_status: "approved",
  };
  open("/onay", { "/api/review": [done, item] });
  const hide = await screen.findByLabelText("Onaylananları gizle (1)");
  expect(screen.queryByRole("button", { name: /Ek sınav/ })).toBeNull();

  await userEvent.click(screen.getByRole("button", { name: "Onayla" }));
  expect(await screen.findByRole("button", { name: /Almanca.*Onaylandı/ })).toBeTruthy();

  await userEvent.click(hide);
  await userEvent.click(screen.getByRole("button", { name: /Ek sınav/ }));
  expect(screen.getByRole("heading", { name: "Ek sınav" })).toBeTruthy();
});

test("with nothing left to check, the review page is empty but can show all", async () => {
  open("/onay", { "/api/review": [{ ...item, review_status: "approved" }] });
  const hide = await screen.findByLabelText("Onaylananları gizle (1)");
  expect(screen.getByText(/^0 değer kontrol bekliyor/)).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Almanca/ })).toBeNull();
  await userEvent.click(hide);
  expect(screen.getByRole("button", { name: /Almanca/ })).toBeTruthy();
});

test("a review list that did not load does not claim that nothing is waiting", async () => {
  const failed = new Response("{}", { status: 500 });
  vi.stubGlobal("fetch", async (url: string) =>
    url === "/api/catalog" ? new Response(JSON.stringify(catalog)) : failed,
  );
  render(
    <MemoryRouter initialEntries={["/onay"]}>
      <App />
    </MemoryRouter>,
  );
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText(/kontrol bekliyor/)).toBeNull();
});

test("an example question fills in the box but is not sent", async () => {
  const sent = open("/soru", {});
  const box = (await screen.findByLabelText("Sorun")) as HTMLTextAreaElement;
  const examples = within(screen.getByRole("main")).getAllByRole("button");
  expect(examples).toHaveLength(3);
  await userEvent.click(examples[0]!);
  expect(box.value).toBe(examples[0]!.textContent);
  expect(document.activeElement).toBe(box);
  expect(sent.map(([url]) => url)).toEqual(["/api/catalog"]);
});
