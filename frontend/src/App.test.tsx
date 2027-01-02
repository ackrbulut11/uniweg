import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { App } from "./App";
import type { ApiProfile, ProgramResult, ReviewItem, Status } from "./api";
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
  is_absent: false,
  quote: "DSH-2",
  url: "https://example.org/x",
  more_evidence: [],
  checked_at: "2027-01-01",
  note: null,
  alternatives: ["İngilizce"],
  review_status: "pending",
};

/** Answers each path with fixed data, or with a function of the body, and records what was sent. */
function open(path: string, responses: Record<string, unknown>) {
  const sent: [string, unknown][] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit) => {
    const request = init.body && JSON.parse(String(init.body));
    sent.push([url, request]);
    const answer = ({ "/api/catalog": catalog, ...responses } as Record<string, unknown>)[url];
    const body = typeof answer === "function" ? answer(request) : answer;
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
  open("/programlar", { "/api/rank": { german_grade: null, programs: [program] } });
  expect(await screen.findByRole("heading", { name: "1 şart belirsiz" })).toBeTruthy();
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
  open("/programlar", { "/api/rank": { german_grade: null, programs } });
  expect((await screen.findAllByText(expected)).length).toBeGreaterThan(0);
});

test("a degree without programs says so", async () => {
  localStorage.setItem("uniweg.profile", JSON.stringify({ degree: "doctorate" }));
  open("/programlar", { "/api/rank": { german_grade: null, programs: [] } });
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

test("approved value and contradiction are explained in words, without source numbers", async () => {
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
      answer: "Ücretsiz [1], [2]. Uni B ise [1, 2] ve [3] ister.",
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
  expect(warning.parentElement!.textContent).toMatch(/Ücretsiz.*900 Euro/s);
  expect(screen.getByText("Ücretsiz. Uni B ise ister.")).toBeTruthy();
  expect(screen.queryByText(/\[\d/)).toBeNull();
  // A reader cannot do anything with the number of removed lines.
  expect(screen.queryByText(/çıkarıldı/)).toBeNull();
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

test("the review page shows that it loads, and marks only a new approval", async () => {
  const old = { ...item, requirement_id: 8, field: "english", label: "İngilizce", review_status: "approved" };
  let resolve!: (response: Response) => void;
  const promise = new Promise<Response>((done) => (resolve = done));
  vi.stubGlobal("fetch", (url: string) => {
    if (url === "/api/review") return promise;
    return Promise.resolve(
      url === "/api/catalog" ? new Response(JSON.stringify(catalog)) : new Response(null, { status: 204 }),
    );
  });
  render(
    <MemoryRouter initialEntries={["/onay"]}>
      <App />
    </MemoryRouter>,
  );
  await screen.findByRole("heading", { name: "Onay" });
  expect(screen.getByRole("status").textContent).toBe("Yükleniyor");
  expect(document.querySelectorAll(".skeleton")).toHaveLength(2);

  resolve(new Response(JSON.stringify([item, old])));
  await userEvent.click(await screen.findByRole("button", { name: "Onayla" }));
  await waitFor(() => expect(document.querySelector(".approval.drawn")).toBeTruthy());
  expect(document.querySelector(".skeleton")).toBeNull();

  await userEvent.click(screen.getByLabelText(/Onaylananları gizle/));
  await userEvent.click(screen.getByRole("button", { name: /İngilizce.*Onaylandı/ }));
  expect(document.querySelector(".approval")).toBeTruthy();
  expect(document.querySelector(".approval.drawn")).toBeNull();
});

test("a grade that cannot be read is marked, an empty one is not", async () => {
  localStorage.setItem("uniweg.profile", JSON.stringify({ degree: "master" }));
  open("/", { "/api/rank": { german_grade: null, programs: [] } });
  await userEvent.click(await screen.findByRole("button", { name: /^Lisans/ }));
  const grade = screen.getByLabelText(/Not ortalaması/);
  expect(grade.getAttribute("aria-invalid")).toBeNull();
  await userEvent.type(grade, "abc");
  expect(grade.getAttribute("aria-invalid")).toBe("true");
  await userEvent.clear(grade);
  expect(grade.getAttribute("aria-invalid")).toBeNull();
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

const check = (label: string, status: Status, field = label) => ({
  ...program.checks[0]!,
  field,
  label,
  status,
});

test("a row says what is missing, and the detail puts the problems first", async () => {
  const programs: ProgramResult[] = [
    {
      ...program,
      university: "Uni A",
      checks: [check("İngilizce", "met"), check("Almanca", "unclear"), check("Ek sınav", "unclear")],
    },
    {
      ...program,
      program_id: "q",
      university: "Uni B",
      program: "Data Science",
      status: "missing",
      checks: [check("Ücret", "met"), check("En düşük not", "unclear"), check("Almanca", "missing")],
    },
  ];
  open("/programlar?sekme=all", { "/api/rank": { german_grade: null, programs } });

  const [first, second] = [
    await screen.findByRole("button", { name: /Uni A/ }),
    screen.getByRole("button", { name: /Uni B/ }),
  ];
  expect(first.textContent).toMatch(/^Würzburg.*Informatik.*Uni A.*Belirsiz: 2 şart/);
  expect(within(first).getByRole("img", { name: "1 tutuyor, 2 belirsiz" })).toBeTruthy();
  expect(second.textContent).toMatch(/^Kiel.*Data Science.*Uni B.*Eksik: Almanca/);

  await userEvent.click(second);
  const main = within(screen.getByRole("main"));
  expect(main.getByRole("heading", { level: 2, name: /Kiel.*Data Science/ })).toBeTruthy();
  expect(main.getAllByRole("heading", { level: 3 }).map((h) => h.textContent)).toEqual([
    "1 şart eksik",
    "1 şart belirsiz",
    "1 şart tutuyor",
  ]);
});

const reachable = { ...program, university: "Uni A" };
const shut: ProgramResult = {
  ...program,
  program_id: "q",
  university: "Uni B",
  program: "Data Science",
  status: "missing",
  checks: [check("Almanca", "missing", "german")],
};

test("the list opens with the programs that are still possible", async () => {
  open("/programlar", { "/api/rank": { german_grade: null, programs: [reachable, shut] } });
  expect(await screen.findByRole("button", { name: /Uni A/ })).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Uni B/ })).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: "Bir şart eksik 1" }));
  expect(screen.getByRole("button", { name: /Uni B/ })).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Uni A/ })).toBeNull();
});

test("if nothing is possible, the list shows everything instead of an empty page", async () => {
  open("/programlar", { "/api/rank": { german_grade: null, programs: [shut] } });
  expect(await screen.findByRole("button", { name: /Uni B/ })).toBeTruthy();
});

test("the list can be limited to one town", async () => {
  open("/programlar?sehir=Kiel&sekme=all", {
    "/api/rank": { german_grade: null, programs: [reachable, shut] },
  });
  expect(await screen.findByRole("button", { name: /Uni B/ })).toBeTruthy();
  expect(screen.queryByRole("button", { name: /Uni A/ })).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: /Yalnızca Kiel/ }));
  expect(screen.getByRole("button", { name: /Uni A/ })).toBeTruthy();
});

/** ÖRNEK rule: Uni B accepts a German certificate, everything else stays as it is. */
const needsGerman = ({ profile }: { profile: ApiProfile }) => ({
  german_grade: null,
  programs: profile.german
    ? [reachable, { ...shut, status: "met", checks: [check("Almanca", "met", "german")] }]
    : [reachable, shut],
});

test("a slider tries a value, the list follows and the profile stays", async () => {
  const sent = open("/kesfet", { "/api/rank": needsGerman });
  expect(await screen.findByRole("heading", { name: "1 program sana açık olabilir." })).toBeTruthy();
  const german = within(screen.getByRole("region", { name: "Almanca" }));
  expect(german.getByText("1", { selector: "b" })).toBeTruthy(); // one program is stopped here
  expect(german.getByRole("link", { name: /Kiel/ }).getAttribute("href")).toBe(
    "/programlar?sekme=all&program=q",
  );

  const before = localStorage.getItem("uniweg.profile");
  await userEvent.click(await german.findByRole("button", { name: /TestDaF 3 alırsan.*\+1/ }));
  expect(await screen.findByRole("heading", { name: "2 program sana açık olabilir." })).toBeTruthy();
  expect(screen.getByText(/Almanca: TestDaF 3/)).toBeTruthy();
  expect(localStorage.getItem("uniweg.profile")).toBe(before);
  expect(sent.every(([url]) => url === "/api/catalog" || url === "/api/rank")).toBe(true);

  // The list uses the same trial and says so.
  await userEvent.click(screen.getByRole("link", { name: "Programlar" }));
  expect(await screen.findByRole("button", { name: /Uni B/ })).toBeTruthy();
  await userEvent.click(screen.getByRole("button", { name: "Profilime dön" }));
  await waitFor(() => expect(screen.queryByRole("button", { name: /Uni B/ })).toBeNull());
  expect(screen.queryByText(/Deneme:/)).toBeNull();
});

test("the grade can be typed as a GPA or a German grade", async () => {
  const sent = open("/kesfet", { "/api/rank": { german_grade: null, programs: [reachable] } });
  const region = within(await screen.findByRole("region", { name: "Alman notu" }));
  const box = region.getByRole("textbox", { name: "GPA" });
  await userEvent.type(box, "3.15");
  expect(region.getByText("2,28")).toBeTruthy();
  await waitFor(() =>
    expect(JSON.stringify(sent)).toContain('"grade":{"value":3.15,"best":4,"passing":2}'),
  );

  await userEvent.click(region.getByRole("radio", { name: "Alman notu" }));
  const german = region.getByRole<HTMLInputElement>("textbox", { name: "Alman notu" });
  expect(german.value).toBe("2,28");
  await userEvent.clear(german);
  await userEvent.type(german, "1,7");
  await userEvent.click(region.getByRole("radio", { name: "GPA" }));
  expect(region.getByRole<HTMLInputElement>("textbox").value).toBe("3,53");

  // A number outside the scale is refused in words, and the last valid value stays.
  await userEvent.clear(region.getByRole("textbox"));
  await userEvent.type(region.getByRole("textbox"), "5");
  expect(region.getByText("2 ile 4 arasında bir not yaz.")).toBeTruthy();
});

test("the grade of the profile is shown as it was typed", async () => {
  // 77.7 is 2.34 in German grades, and 2.34 alone would lead back to 77.67.
  const bachelorGrade = { value: "77,7", system: "tr_100", best: "100", passing: "50" };
  localStorage.setItem("uniweg.profile", JSON.stringify({ grades: { master: bachelorGrade } }));
  open("/kesfet", { "/api/rank": { german_grade: null, programs: [reachable] } });
  const box = await screen.findByRole<HTMLInputElement>("textbox", { name: "GPA" });
  expect(box.value).toBe("77,7");
});

test("telc, DSH and TOEFL can be tried, not only TestDaF and IELTS", async () => {
  const sent = open("/kesfet", { "/api/rank": { german_grade: null, programs: [reachable] } });
  const german = within(await screen.findByRole("region", { name: "Almanca" }));
  await userEvent.selectOptions(german.getByLabelText("Almanca sınavı"), "telc, Goethe, ÖSD");
  fireEvent.change(german.getByRole("slider"), { target: { value: "5" } });
  await waitFor(() =>
    expect(JSON.stringify(sent)).toContain('"german":{"test":"cefr","level":"C1"}'),
  );
  const english = within(screen.getByRole("region", { name: "İngilizce" }));
  await userEvent.selectOptions(english.getByLabelText("İngilizce sınavı"), "TOEFL (0-120)");
  fireEvent.change(english.getByRole("slider"), { target: { value: "46" } });
  expect(english.getByText("TOEFL 95")).toBeTruthy();
  expect(screen.getByText(/Almanca: C1 belgesi, İngilizce: TOEFL 95/)).toBeTruthy();
});

test("the profile shows the German grade next to the typed one", async () => {
  open("/", {});
  await userEvent.click(await screen.findByRole("button", { name: /^Lisans/ }));
  await userEvent.type(screen.getByLabelText("Not ortalaması (GPA)"), "3,15");
  expect(within(screen.getByRole("main")).getByText(/Alman notuyla yaklaşık 2,28/)).toBeTruthy();
  expect(screen.getByRole("button", { name: /^Lisans 3,15 Alman notu 2,28/ })).toBeTruthy();
});

test("before the answer arrives, or without one, no number is claimed", async () => {
  vi.stubGlobal("fetch", async (url: string) =>
    url === "/api/catalog"
      ? new Response(JSON.stringify(catalog))
      : new Response("{}", { status: 500 }),
  );
  render(
    <MemoryRouter initialEntries={["/kesfet"]}>
      <App />
    </MemoryRouter>,
  );
  expect(await screen.findByText("Karşılaştırılıyor.")).toBeTruthy();
  expect(screen.queryByText(/takıldı/)).toBeNull();
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText(/takıldı|Karşılaştırılıyor/)).toBeNull();
});

test("an exam the source does not name is not advertised as a gain", async () => {
  // ÖRNEK rule: with any German certificate the requirement becomes unclear, not met.
  const unclear = { ...shut, status: "unclear", checks: [check("Almanca", "unclear", "german")] };
  open("/kesfet", {
    "/api/rank": ({ profile }: { profile: ApiProfile }) => ({
      german_grade: null,
      programs: [profile.german ? unclear : shut],
    }),
  });
  const german = within(await screen.findByRole("region", { name: "Almanca" }));
  expect(german.getByText("TestDaF 3 ile 1 program yalnızca belirsiz olur.")).toBeTruthy();
  expect(german.queryByRole("button")).toBeNull();
  expect(german.getByRole("link", { name: /Kiel/ }).className).not.toContain("near");
});

test("a program stopped by something without a slider is shown, not lost", async () => {
  const late = {
    ...shut,
    status: "eliminated",
    checks: [check("Son başvuru tarihi", "eliminated", "application_deadline")],
  };
  open("/kesfet", { "/api/rank": { german_grade: null, programs: [late] } });
  const others = within(await screen.findByRole("region", { name: "Diğer şartlar" }));
  expect(others.getByRole("link", { name: /Kiel/ })).toBeTruthy();
});

test("the map counts what is possible and tells apart towns without a program", async () => {
  open("/kesfet?gorunum=harita", {
    "/api/rank": { german_grade: null, programs: [reachable, { ...reachable, program_id: "r" }, shut] },
  });
  const town = await screen.findByRole("button", { name: "Würzburg: 1 üniversite, 2 program sana açık olabilir" });
  expect(town.textContent).toBe("Würzburg2");
  await userEvent.click(screen.getByRole("button", { name: "Üniversite say" }));
  expect(town.textContent).toBe("Würzburg1");
  expect(screen.queryByRole("button", { name: /Berlin/ })).toBeNull(); // nothing recorded there

  await userEvent.click(screen.getByRole("button", { name: "Kiel: sana uyan program yok" }));
  expect(screen.getByRole("heading", { name: "Kiel" })).toBeTruthy();
  expect(screen.getByRole("link", { name: /Data Science.*Eksik: Almanca/ })).toBeTruthy();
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
  open("/programlar", { "/api/rank": { german_grade: null, programs } });

  const row = await screen.findByRole("button", { name: /Uni B/ });
  await userEvent.click(row);
  await new Promise(requestAnimationFrame);
  const heading = screen.getByRole("heading", { level: 2, name: /Informatik/ });
  expect(document.activeElement).toBe(isPhone ? heading : row);
  expect(scrolledTo).toEqual(isPhone ? [screen.getByRole("main")] : []);

  // The way back leads to the same row.
  await userEvent.click(screen.getByRole("button", { name: "Listeye dön" }));
  expect(document.activeElement).toBe(row);
});

test("a link to a program leads to its detail on a phone", async () => {
  vi.stubGlobal("matchMedia", () => ({ matches: true }));
  Element.prototype.scrollIntoView = () => {};
  open("/programlar?sekme=all&program=q", {
    "/api/rank": { german_grade: null, programs: [reachable, shut] },
  });
  const heading = await screen.findByRole("heading", { level: 2, name: /Data Science/ });
  await waitFor(() => expect(document.activeElement).toBe(heading));
});

test("another page starts at the top", async () => {
  const scrollTo = vi.fn(async () => {}); // new versions of Chrome return a promise
  vi.stubGlobal("scrollTo", scrollTo);
  open("/kesfet", { "/api/rank": { german_grade: null, programs: [shut] } });
  const link = await screen.findByRole("link", { name: /Kiel Data Science/ });
  scrollTo.mockClear();
  await userEvent.click(link);
  expect(scrollTo).toHaveBeenCalledWith(0, 0);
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
