import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import type { Answer } from "./api";
import { App } from "./App";
import { catalog } from "./fixtures";
import { EXAMPLE_QUESTIONS } from "./pages/AskPage";
import type { Question } from "./questions";

const KEY = "uniweg.questions";

const answerOf = (text: string | null): Answer => ({
  found: text !== null,
  answer: text,
  fake_model: false,
  removed_claims: 0,
  conflicts: [],
  passages: [],
});

const entry = (id: string, change: Partial<Question> = {}): Question => ({
  id,
  question: `Soru ${id}?`,
  language: "tr",
  askedAt: "2027-01-02T10:00:00.000Z",
  answer: answerOf(`Cevap ${id}.`),
  error: null,
  ...change,
});

const stored = (): Question[] => JSON.parse(localStorage.getItem(KEY) ?? "[]");
const store = (...entries: unknown[]) => localStorage.setItem(KEY, JSON.stringify(entries));

/** Opens the app. Each question waits until the test calls reply() or fail(). */
function open(path = "/soru") {
  const sent: [string, string | undefined][] = [];
  const waiting: ((response: Response) => void)[] = [];
  vi.stubGlobal("fetch", (url: string, init?: RequestInit) => {
    sent.push([url, init?.body as string | undefined]);
    if (url === "/api/ask") return new Promise<Response>((resolve) => waiting.push(resolve));
    const body = url === "/api/catalog" ? catalog : { german_grade: null, programs: [] };
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
  const respond = (response: Response) => act(async () => waiting.shift()!(response));
  return {
    sent,
    asked: () => sent.filter(([url]) => url === "/api/ask").length,
    reply: (text: string | null) => respond(new Response(JSON.stringify(answerOf(text)))),
    fail: (detail: string) => respond(new Response(JSON.stringify({ detail }), { status: 503 })),
  };
}

const button = (name: string) => screen.getByRole("button", { name }) as HTMLButtonElement;
const goTo = (name: RegExp) => userEvent.click(screen.getByRole("link", { name }));
const main = () => within(screen.getByRole("main"));
const row = (name: RegExp) =>
  within(screen.getByRole("list", { name: "Geçmiş sorular" })).getByRole("button", { name });

async function ask(question: string) {
  await userEvent.type(await screen.findByLabelText("Sorun"), question);
  await userEvent.click(button("Sor"));
}

test("the answer arrives while the user is on another page", async () => {
  const { sent, reply } = open();
  await ask("Burs var mı?");
  expect(stored()).toMatchObject([{ question: "Burs var mı?", answer: null, error: null }]);
  expect(button("Sor").disabled).toBe(true);

  await goTo(/^Profil/);
  expect(screen.getByRole("link", { name: /^Soru sor.*cevap hazırlanıyor/ })).toBeTruthy();
  await goTo(/^Soru sor/);
  expect(main().getByRole("heading", { name: "Burs var mı?" })).toBeTruthy();
  expect(screen.getByRole("status").textContent).toContain("cevap hazırlanıyor");

  await goTo(/^Profil/);
  await reply("Evet. [1]");
  expect(screen.getByRole("link", { name: /^Soru sor.*yeni cevap var/ })).toBeTruthy();
  await goTo(/^Soru sor/);
  expect(main().getByText("Evet.")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Soru sor" })).toBeTruthy(); // seen now

  // The question went to one address only.
  const withQuestion = sent.filter(([url, body]) => `${url} ${body}`.includes("Burs"));
  expect(withQuestion).toEqual([["/api/ask", '{"question":"Burs var mı?"}']]);
});

test("Enter sends the question, Shift+Enter starts a new line", async () => {
  const { asked } = open();
  const box = (await screen.findByLabelText("Sorun")) as HTMLTextAreaElement;
  await userEvent.type(box, "Burs{Shift>}{Enter}{/Shift}var mı?");
  expect(box.value).toBe("Burs\nvar mı?");
  expect(asked()).toBe(0);
  await userEvent.type(box, "{Enter}");
  expect(asked()).toBe(1);
  expect(box.value).toBe("");

  // The button is disabled while an answer is on the way, so Enter does nothing either.
  await userEvent.type(box, "Yeni mi?{Enter}");
  expect(asked()).toBe(1);
  expect(box.value).toBe("Yeni mi?");
});

test("an answer that arrives while an older one is read stays marked as new", async () => {
  store(entry("eski"));
  const { reply } = open();
  await ask("Yeni mi?");
  await userEvent.click(row(/eski/));
  expect(main().getByText("Cevap eski.")).toBeTruthy();
  await reply("Evet.");
  expect(main().getByText("Cevap eski.")).toBeTruthy();
  expect(screen.getByRole("link", { name: /yeni cevap var/ })).toBeTruthy();
  await userEvent.click(row(/Yeni mi/));
  expect(main().getByText("Evet.")).toBeTruthy();
  expect(screen.queryByRole("link", { name: /yeni cevap var/ })).toBeNull();
});

test("questions and answers survive a reload", async () => {
  const { reply } = open();
  await ask("Burs var mı?");
  await reply(null);
  cleanup();
  open();
  expect(await screen.findByText(/bulamadım\./)).toBeTruthy();
  expect(row(/Burs var mı/).textContent).toContain("Bulunamadı");
});

test("the day of the question is the day of the user", async () => {
  store(entry("a", { askedAt: new Date(2027, 0, 2, 0, 30).toISOString() }));
  open();
  expect(await screen.findByText("Soruldu: 2 Ocak 2027")).toBeTruthy();
});

test("a lost answer is explained and can be asked again without a duplicate", async () => {
  store(entry("b"), entry("a", { answer: null }));
  const { asked, reply } = open();
  await screen.findByLabelText("Sorun");
  expect(row(/Soru a/).textContent).toContain("Cevap gelmedi");
  await userEvent.click(row(/Soru a/));
  expect(main().getByText("Cevap gelmeden sayfa kapandı ya da yenilendi.")).toBeTruthy();
  await userEvent.click(button("Tekrar sor"));
  expect(row(/Soru a/).textContent).toContain("Cevap bekleniyor");
  await reply("Şimdi geldi.");
  expect(main().getByText("Şimdi geldi.")).toBeTruthy();
  expect(stored().map((q) => q.id)).toEqual(["a", "b"]); // the newest first
  expect(asked()).toBe(1);
});

test("a failed question shows the error and can be asked again", async () => {
  const { reply, fail } = open();
  await ask("Burs var mı?");
  await goTo(/^Profil/);
  await fail("Model yoğun.");
  expect(screen.queryByRole("link", { name: /yeni cevap var/ })).toBeNull();
  await goTo(/^Soru sor.*cevap gelmedi/);
  expect(screen.getByRole("alert").textContent).toBe("Model yoğun.");
  await userEvent.click(button("Tekrar sor"));
  expect(screen.queryByRole("alert")).toBeNull();
  await reply("Evet.");
  expect(stored()).toMatchObject([{ question: "Burs var mı?", error: null }]);
  expect(stored()).toHaveLength(1);
});

describe("a question that was answered before", () => {
  const known = entry("a", { question: "Burs var mı?" });
  const NOTE = "Bu soruyu daha önce sordun, kayıtlı cevap gösteriliyor.";

  test("is not sent again, the saved answer is shown", async () => {
    store(entry("b"), known);
    const { asked } = open();
    await ask("  BURS VAR MI? ");
    expect(main().getByText(NOTE)).toBeTruthy();
    expect(main().getByText("Cevap a.")).toBeTruthy();
    expect(asked()).toBe(0);
    await userEvent.click(row(/Soru b/));
    expect(screen.queryByText(NOTE)).toBeNull();
  });

  test("is sent on request and replaces the entry", async () => {
    store(entry("b"), known);
    const { asked, reply } = open();
    await ask("Burs var mı?");
    await userEvent.click(button("Yeniden sor"));
    expect(asked()).toBe(1);
    expect(screen.queryByText(NOTE)).toBeNull();
    await reply("Artık yok.");
    expect(main().getByText("Artık yok.")).toBeTruthy();
    expect(stored().map((q) => [q.id, q.answer?.answer])).toEqual([
      ["a", "Artık yok."],
      ["b", "Cevap b."],
    ]);
  });

  test("keeps the saved answer if the new request fails", async () => {
    store(known);
    const { fail } = open();
    await ask("Burs var mı?");
    await userEvent.click(button("Yeniden sor"));
    await fail("Kota doldu.");
    expect(screen.getByRole("alert").textContent).toBe("Kota doldu.");
    expect(main().getByText("Cevap a.")).toBeTruthy();
    expect(stored()).toEqual([{ ...known, error: "Kota doldu." }]);
  });
});

describe("the language of an answer", () => {
  const burs = entry("a", { question: "STIPENDIUM INFO?" });

  test("an answer in another language does not count as the answer", async () => {
    store(burs);
    const { asked, reply } = open();
    await screen.findByLabelText("Sorun");
    await userEvent.click(button("DE Deutsch"));
    await userEvent.type(screen.getByLabelText("Deine Frage"), "Stipendium Info?");
    await userEvent.click(button("Fragen"));
    expect(asked()).toBe(1);
    await reply("Ja.");
    expect(stored().map((q) => [q.language, q.answer?.answer])).toEqual([
      ["de", "Ja."],
      ["tr", "Cevap a."],
    ]);
  });

  test.each([
    ["DE Deutsch", "Deine Frage", "Fragen"],
    ["EN English", "Your question", "Ask"],
  ])("I and i are the same letter: %s", async (language, box, send) => {
    store({ ...burs, language: language.slice(0, 2).toLowerCase() });
    const { asked } = open();
    await screen.findByLabelText("Sorun");
    await userEvent.click(button(language));
    await userEvent.type(screen.getByLabelText(box), "Stipendium Info?");
    await userEvent.click(button(send));
    expect(asked()).toBe(0);
  });

  test("an entry without a language is Turkish", async () => {
    const { language: _, ...old } = entry("a", { question: "Burs var mı?" });
    store(old);
    const { asked } = open();
    await ask("Burs var mı?");
    expect(asked()).toBe(0);
    expect(stored()[0]!.language).toBe("tr");
  });
});

test("typing a failed question again sends it, without a duplicate", async () => {
  store(entry("a", { question: "Burs var mı?", answer: null, error: "Model yoğun." }));
  const { asked, reply } = open();
  await ask("Burs var mı?");
  await reply("Evet.");
  expect(asked()).toBe(1);
  expect(stored()).toHaveLength(1);
});

test("one question can be deleted, also while its answer is on the way", async () => {
  store(entry("a"));
  const { reply } = open();
  await ask("Gizli mi?");
  await userEvent.click(button("Bu soruyu sil"));
  expect(stored().map((q) => q.id)).toEqual(["a"]);
  expect(button("Sor").disabled).toBe(false);
  await reply("Geç geldi.");
  expect(stored().map((q) => q.id)).toEqual(["a"]);
  expect(screen.getByRole("link", { name: "Soru sor" })).toBeTruthy();
});

test("the whole history is deleted only after a confirmation", async () => {
  store(entry("a"), entry("b"));
  open();
  await screen.findByLabelText("Sorun");
  vi.stubGlobal("confirm", () => false);
  await userEvent.click(button("Geçmişi sil"));
  expect(stored()).toHaveLength(2);
  vi.stubGlobal("confirm", () => true);
  await userEvent.click(button("Geçmişi sil"));
  expect(localStorage.getItem(KEY)).toBeNull();
  expect(screen.getByRole("heading", { name: "Ne sorabilirsin?" })).toBeTruthy();
  expect(screen.queryByText("Geçmiş sorular")).toBeNull();
});

test("a history deleted in another tab does not come back", async () => {
  store(entry("a"));
  open();
  await screen.findByText("Cevap a.");
  localStorage.removeItem(KEY);
  act(() => void window.dispatchEvent(new StorageEvent("storage", { key: KEY })));
  expect(screen.queryByText("Cevap a.")).toBeNull();
  expect(localStorage.getItem(KEY)).toBeNull();
});

test("'Yeni soru' leads back to the examples and the text box", async () => {
  store(entry("a"));
  open();
  await userEvent.click(await screen.findByRole("button", { name: "Yeni soru" }));
  expect(document.activeElement).toBe(screen.getByLabelText("Sorun"));
  for (const name of EXAMPLE_QUESTIONS) expect(button(name)).toBeTruthy();
});

test("a question that is not sent yet is still there on return", async () => {
  open();
  await userEvent.type(await screen.findByLabelText("Sorun"), "Yarım kal");
  await goTo(/^Profil/);
  await goTo(/^Soru sor/);
  expect((screen.getByLabelText("Sorun") as HTMLTextAreaElement).value).toBe("Yarım kal");
});

test.each([
  ["no JSON", "{oops"],
  ["no list", '{"id":"a"}'],
  [
    "broken entries",
    JSON.stringify([null, 3, { id: "x" }, { ...entry("y"), answer: { passages: [{}] } }]),
  ],
])("broken storage is ignored: %s", async (_, text) => {
  localStorage.setItem(KEY, text);
  open();
  expect(await screen.findByRole("heading", { name: "Ne sorabilirsin?" })).toBeTruthy();
});

test("at most 30 questions are kept", async () => {
  store(...Array.from({ length: 30 }, (_, i) => entry(`${i}`)));
  open();
  await ask("Yeni mi?");
  expect(stored()).toHaveLength(30);
  expect(stored()[0]!.question).toBe("Yeni mi?");
  expect(stored().at(-1)!.id).toBe("28");
});

describe("storage that refuses to save", () => {
  afterEach(() => vi.restoreAllMocks());

  /** Saves only texts that the test accepts, like a browser with little space. */
  function limitStorage(fits: (text: string) => boolean) {
    const setItem = Storage.prototype.setItem;
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(function (this: Storage, key, text) {
      if (key === KEY && !fits(text)) throw new DOMException("full", "QuotaExceededError");
      setItem.call(this, key, text);
    });
  }

  test("the oldest questions make room", async () => {
    store(entry("a"), entry("b"), entry("c"));
    limitStorage((text) => JSON.parse(text).length <= 2);
    const { reply } = open();
    await ask("Yeni mi?");
    await reply("Evet.");
    expect(stored().map((q) => q.question)).toEqual(["Yeni mi?", "Soru a?"]);
  });

  test("without any storage the answer is still shown", async () => {
    limitStorage(() => false);
    const { reply } = open();
    await ask("Burs var mı?");
    await reply("Evet.");
    expect(main().getByText("Evet.")).toBeTruthy();
  });
});

test("the waiting time counts from the question and is not read out", async () => {
  open();
  await ask("Burs var mı?");
  const start = Date.parse(stored()[0]!.askedAt);
  await goTo(/^Profil/);
  vi.useFakeTimers({ toFake: ["Date", "setInterval", "clearInterval"], now: start + 12_000 });
  try {
    act(() => screen.getByRole("link", { name: /^Soru sor/ }).click());
    expect(screen.getByText("12 saniye").closest("[aria-hidden=true]")).toBeTruthy();
    expect(screen.getByRole("status").textContent).not.toMatch(/\d/);
    expect(screen.getByText("Başka sayfaya geçebilirsin, cevap burada bekler.")).toBeTruthy();
    expect(screen.queryByText(/bir dakika sürebilir/)).toBeNull();
    act(() => void vi.advanceTimersByTime(8_000));
    expect(screen.getByText("20 saniye")).toBeTruthy();
    expect(
      screen.getByText("Uygulama yeni açıldıysa ilk cevap bir dakika sürebilir."),
    ).toBeTruthy();
  } finally {
    vi.useRealTimers();
  }
});

test("on a phone, coming back to a new answer leads to it", async () => {
  vi.stubGlobal("matchMedia", () => ({ matches: true }));
  Element.prototype.scrollIntoView = () => {};
  const { reply } = open();
  await ask("Burs var mı?");
  await goTo(/^Profil/);
  await reply("Evet.");
  await goTo(/^Soru sor/);
  const heading = main().getByRole("heading", { name: "Burs var mı?" });
  await waitFor(() => expect(document.activeElement).toBe(heading));
});
