import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import type { ApiProfile, Answer, Catalog, ProgramResult, ReviewItem, Status } from "./api";
import { App } from "./App";
import { catalog } from "./fixtures";
import { type Language, saveLanguage } from "./i18n";
import { de } from "./i18n/de";

// ÖRNEK data: what the backend writes is "<language>" and a word, so the tests see its language.
const catalogIn = (language: string): Catalog => ({
  ...catalog,
  intake_label: `${language} intake`,
  degrees: catalog.degrees.map((d, i) => ({ ...d, label: `${language} degree`, program_count: i })),
  subject_areas: { mathematics: `${language} subject` },
  study_fields: { computer_engineering: `${language} field` },
  grade_systems: catalog.grade_systems.map((s) => ({ ...s, label: `${language} ${s.best}` })),
});

const evidence = {
  quote: "180 ECTS",
  url: "https://example.org/x",
  checked_at: "2026-10-15",
  more: [],
};

function programIn(language: string, id: string, ...statuses: Status[]): ProgramResult {
  return {
    program_id: id,
    university: id === "a" ? "Uni A" : "Uni B",
    program: `Informatik ${id}`,
    is_example: true,
    status: statuses.at(-1)!,
    reason: `${language} reason`,
    deadline: id === "a" ? { date: "2099-03-15", is_estimate: true } : null,
    area_match: false,
    checks: statuses.map((status, i) => ({
      field: ["german", "english", "min_grade", "application_deadline"][i]!,
      label: `${language} label ${i}`,
      status,
      reason: `${language} reason`,
      value_text: `${language} Value`,
      review_status: "pending",
      note: `${language} note`,
      alternative_group: null,
      evidence,
    })),
  };
}

const rankIn = (language: string) => ({
  german_grade: null,
  programs: [
    programIn(language, "a", "met", "met", "unclear"),
    programIn(language, "b", "missing", "eliminated"),
    programIn(language, "c", "met", "unclear", "eliminated"),
    programIn(language, "d", "unclear", "unclear", "met", "missing"),
    programIn(language, "e", "met"),
  ],
});

const reviewIn = (language: string): ReviewItem[] =>
  (["pending", "approved", "rejected"] as const).map((review_status, i) => ({
    requirement_id: i,
    program_id: "a",
    university: "Uni A",
    program: "Informatik",
    is_example: true,
    field: `field${i}`,
    label: `${language} label ${i}`,
    hint: "DSH-2",
    value_text: "DSH-2",
    is_absent: true,
    quote: null,
    url: null,
    more_evidence: [],
    checked_at: "2026-10-15",
    note: null,
    alternatives: ["A", "B"],
    review_status,
  }));

const passage = {
  content: "180 ECTS",
  heading: "Zulassung",
  page: 7,
  url: "https://example.org/po.pdf",
  university: "Uni A",
  program: "Informatik",
  is_example: true,
  fetched_at: "2026-10-15",
  value_text: "180 ECTS",
};

const answer: Answer = {
  found: true,
  answer: "180 ECTS [1]",
  fake_model: true,
  removed_claims: 1,
  conflicts: [{ program: "Informatik", label: "ECTS", approved: "180", passage: 1, sentence: "210" }],
  passages: [
    { ...passage, number: 1, cited: true },
    { ...passage, number: 2, cited: false },
  ],
};

/** Opens the app. The backend answers in the language of the request. Returns the requests. */
function open(path: string) {
  const sent: { url: string; language: string; profile?: ApiProfile }[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit) => {
    const language = new Headers(init.headers).get("Accept-Language")!;
    sent.push({ url, language, profile: init.body && JSON.parse(String(init.body)).profile });
    const body = {
      "/api/catalog": () => catalogIn(language),
      "/api/rank": () => rankIn(language),
      "/api/review": () => reviewIn(language),
      "/api/rank/testdaf": () => ({
        changes: [
          { ...programIn(language, "a", "met"), before: "unclear", after: "missing", checks: [] },
          { ...programIn(language, "b", "met"), before: "missing", after: "missing", checks: [] },
        ],
      }),
    }[url]!();
    return new Response(JSON.stringify(body));
  });
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
  return sent;
}

const choose = (name: string) => userEvent.click(screen.getByRole("button", { name }));

/** Everything a user can see or hear, as separate texts. */
function visibleTexts(): string[] {
  const texts: string[] = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) texts.push(walker.currentNode.textContent!);
  for (const element of document.body.querySelectorAll("*")) {
    for (const name of ["aria-label", "aria-valuetext", "title", "placeholder", "alt"]) {
      if (element.hasAttribute(name)) texts.push(element.getAttribute(name)!);
    }
  }
  return texts.map((text) => text.trim()).filter(Boolean);
}

const NAMES = /Türkçe|Türk-Alman Üniversitesi|TAÜ|ÖSD|Bilgisayar Mühendisliği/g;
const TURKISH_WORDS =
  /(?<!\p{L})(bir|ve|veya|ile|için|yok|var|bu|şu|not|notu|soru|sor|cevap|program|üniversite|şehir|puan|belge|gün|ücret|sana|kaynak|hata|lisans)(?!\p{L})/iu;
// Words that are also German or English ones.
const ALSO_OTHER = { de: /^program$/i, en: /^(program|not)$/i };

function expectNoTurkish(language: "de" | "en") {
  for (const text of visibleTexts()) {
    const rest = text.replace(NAMES, "");
    expect(rest, "Turkish letters").not.toMatch(/[ğĞışŞİçÇ]/);
    const word = rest.match(TURKISH_WORDS)?.[1];
    if (word && !ALSO_OTHER[language].test(word)) expect(text, `Turkish word ${word}`).toBe("");
    // A whole text that was not translated, unless the translation is the same.
    if (text in de) expect([de[text as keyof typeof de]].flat(), "not translated").toContain(text);
  }
}

const profile = {
  grades: { master: { value: "3,2", system: "tr_4", best: "4", passing: "2" } },
  germanTest: "testdaf",
  testdaf: { reading: "4", listening: "0", writing: "4", speaking: "" },
  englishTest: "ielts",
  subjectEcts: { mathematics: "12" },
};

describe.each(["de", "en"] as const)("in %s no Turkish is left", (language) => {
  beforeEach(() => {
    saveLanguage(language);
    localStorage.setItem("uniweg.profile", JSON.stringify(profile));
  });

  test.each(["bachelor", "master", "doctorate"])("on the profile page for a %s", async (degree) => {
    localStorage.setItem("uniweg.profile", JSON.stringify({ ...profile, degree }));
    open("/");
    await waitFor(() => expect(document.querySelector(".strip p")).toBeTruthy());
    const topics = document.querySelectorAll<HTMLElement>(".left .row");
    expect(topics.length).toBeGreaterThan(4);
    for (const topic of topics) {
      await userEvent.click(topic);
      expectNoTurkish(language);
    }
  });

  test.each(["", "?gorunum=harita"])("on the explore page %s", async (view) => {
    open(`/kesfet${view}`);
    await waitFor(() => expect(document.querySelector(".map")).toBeTruthy());
    expectNoTurkish(language);
    for (const list of document.querySelectorAll("select")) {
      await userEvent.selectOptions(list, "cefr");
    }
    expectNoTurkish(language);
  });

  test.each(["a", "b", "c", "d"])("on the results page with program %s", async (id) => {
    open(`/programlar?sekme=all&program=${id}`);
    await waitFor(() => expect(document.querySelector(".detail")).toBeTruthy());
    for (const fieldset of document.querySelectorAll(".goal fieldset")) {
      await userEvent.click(within(fieldset as HTMLElement).getAllByRole("radio")[1]!);
    }
    await userEvent.click(document.querySelector<HTMLElement>(".goal .button")!);
    await waitFor(() => expect(document.querySelector(".change")).toBeTruthy());
    expectNoTurkish(language);
  });

  test("on the review page", async () => {
    open("/onay");
    await waitFor(() => expect(document.querySelector(".row")).toBeTruthy());
    await userEvent.click(document.querySelector<HTMLElement>(".left input")!);
    expectNoTurkishExceptNotation(language);
  });

  test("on the ask page, with and without answers", async () => {
    const entry = { id: "1", question: "VPD?", askedAt: "2026-10-15T10:00:00Z", error: null };
    const entries = [
      { ...entry, answer },
      { ...entry, id: "2", answer: null },
      { ...entry, id: "3", answer: { ...answer, found: false, answer: null } },
    ];
    localStorage.setItem("uniweg.questions", JSON.stringify(entries));
    open("/soru");
    await waitFor(() => expect(document.querySelector(".history")).toBeTruthy());
    for (const row of document.querySelectorAll<HTMLElement>(".history .row")) {
      await userEvent.click(row);
      expectNoTurkish(language);
    }
    cleanup();
    localStorage.removeItem("uniweg.questions");
    open("/soru");
    await waitFor(() => expect(document.querySelector(".examples")).toBeTruthy());
    expectNoTurkish(language);
  });

  test("on an unknown page and without a server", async () => {
    open("/xx");
    await waitFor(() => expect(document.querySelector("main h1")).toBeTruthy());
    expectNoTurkish(language);
    cleanup();
    vi.stubGlobal("fetch", () => Promise.reject(new Error("offline")));
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    );
    expect(await screen.findByRole("alert")).toBeTruthy();
    expectNoTurkish(language);
  });
});

/** The reviewer types “kaynakta yok” in every language, because the backend reads that. */
function expectNoTurkishExceptNotation(language: "de" | "en") {
  for (const small of document.querySelectorAll("small")) {
    small.textContent = small.textContent!.replace("kaynakta yok", "");
  }
  expectNoTurkish(language);
}

test("the first visit is German, in the order German, English, Turkish", async () => {
  localStorage.clear();
  vi.resetModules(); // the language is read once, when the app is loaded
  const fresh = await import("./App");
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(catalogIn("de"))));
  render(
    <MemoryRouter>
      <fresh.App />
    </MemoryRouter>,
  );
  expect(await screen.findByRole("heading", { name: "Dein Profil" })).toBeTruthy();
  expect(document.documentElement.lang).toBe("de");
  const menu = within(screen.getByRole("group", { name: "Sprache" }));
  const choices = menu.getAllByRole("button");
  expect(choices.map((b) => b.textContent)).toEqual(["DE Deutsch", "EN English", "TR Türkçe"]);
  expect(choices.map((b) => b.lang)).toEqual(["de", "en", "tr"]);
  expect(choices.map((b) => b.getAttribute("aria-pressed"))).toEqual(["true", "false", "false"]);
});

test("another language changes the texts, asks the backend again and keeps what was typed", async () => {
  saveLanguage("de");
  const sent = open("/");
  await userEvent.click(await screen.findByRole("button", { name: /^Bachelor/ }));
  const grade = screen.getByLabelText("Durchschnittsnote (GPA)") as HTMLInputElement;
  await userEvent.type(grade, "3,15");
  expect(screen.getByText("Etwa 2,28 als deutsche Note")).toBeTruthy();
  await waitFor(() => expect(sent.at(-1)!.profile?.grade?.value).toBe(3.15));
  const before = sent.length;

  await choose("EN English");
  // The page is not built anew: the same box still holds the typed text.
  expect(screen.getByLabelText("Average grade (GPA)")).toBe(grade);
  expect(grade.value).toBe("3,15");
  expect(screen.queryByRole("heading", { name: "Loading" })).toBeNull();
  expect(screen.getByText("About 2.28 as a German grade")).toBeTruthy();
  expect(await screen.findByRole("option", { name: "en 4" })).toBeTruthy();
  await waitFor(() => {
    const after = sent.slice(before).map(({ url, language }) => `${url} ${language}`);
    expect(after.toSorted()).toEqual(["/api/catalog en", "/api/rank en"]);
  });
  expect(sent.slice(0, before).every(({ language }) => language === "de")).toBe(true);
});

test("the choice is still there the next time", async () => {
  open("/");
  await screen.findByRole("heading", { name: "Profilin" });
  await choose("EN English");
  cleanup();
  const sent = open("/");
  expect(await screen.findByRole("heading", { name: "Your profile" })).toBeTruthy();
  expect(sent[0]).toMatchObject({ url: "/api/catalog", language: "en" });
  expect(localStorage.getItem("uniweg.language")).toBe("en");
});

test("the ranking, the goal and the review list come again in the new language", async () => {
  localStorage.setItem("uniweg.profile", JSON.stringify(profile));
  open("/programlar?program=a");
  expect((await screen.findAllByText("tr reason")).length).toBeGreaterThan(0);
  const goal = document.querySelector<HTMLElement>(".goal")!;
  await userEvent.click(within(within(goal).getByRole("group", { name: "Konuşma" })).getByLabelText("4"));
  await userEvent.click(screen.getByRole("button", { name: "Hesapla" }));
  expect(await within(goal).findAllByText("Kalan engel: tr reason")).toHaveLength(2);
  await choose("DE Deutsch");
  expect((await screen.findAllByText("de reason")).length).toBeGreaterThan(0);
  expect(await within(goal).findAllByText("Was noch im Weg steht: de reason")).toHaveLength(2);
  expect(screen.queryByText(/tr (reason|label|note)/)).toBeNull();
  cleanup();

  open("/onay");
  expect(await screen.findByRole("heading", { name: "de label 0" })).toBeTruthy();
  await choose("TR Türkçe");
  expect(await screen.findByRole("heading", { name: "tr label 0" })).toBeTruthy();
});

test("numbers in English use the point, dates the order of the language", async () => {
  localStorage.setItem("uniweg.profile", JSON.stringify(profile));
  const grade = async (language: Language, name: string) => {
    saveLanguage(language);
    open("/kesfet?gorunum=harita");
    const box = await screen.findByRole<HTMLInputElement>("textbox", { name: "GPA" });
    expect(screen.getByRole("radio", { name: "GPA" })).toBeTruthy();
    await userEvent.click(screen.getByRole("radio", { name }));
    const german = screen.getByRole<HTMLInputElement>("textbox", { name }).value;
    const date = document.querySelector(".sign li span")!.textContent;
    cleanup();
    return [box.isConnected, german, date];
  };
  expect(await grade("en", "German grade")).toEqual([false, "2.2", "15 March 2099"]);
  expect(await grade("de", "Deutsche Note")).toEqual([false, "2,2", "15. März 2099"]);
  expect(await grade("tr", "Alman notu")).toEqual([false, "2,2", "15 Mart 2099"]);
});

test("the GPA always says out of how many points", async () => {
  saveLanguage("en");
  open("/kesfet");
  const region = within(await screen.findByRole("region", { name: "German grade" }));
  expect(region.getByText("out of 4")).toBeTruthy();
  await userEvent.click(region.getByRole("radio", { name: "German grade" }));
  expect(region.queryByText(/out of/)).toBeNull();
});

test("German nouns keep their capital letter inside a sentence", async () => {
  saveLanguage("de");
  open("/programlar?sekme=all&program=d");
  expect(await screen.findByText("Bewerbungsfrist: de Value")).toBeTruthy();
  await choose("EN English");
  expect(await screen.findByText("Application deadline: en value")).toBeTruthy();
});
