// The questions of the user with their answers. They are kept in this browser only.
// The hook is used in App, so a request goes on while the user visits other pages.

import { useEffect, useState } from "react";
import { api, type Answer } from "./api";
import { currentLanguage, type Language } from "./i18n";

export interface Question {
  id: string;
  question: string;
  language: Language; // of the question and its answer
  askedAt: string;
  answer: Answer | null;
  error: string | null; // why the last try failed. An older answer stays next to it.
}

/** What the navigation says about the answers. */
export type AnswerNews = "waiting" | "new" | "failed" | null;

const STORAGE_KEY = "uniweg.questions";
const MAX_QUESTIONS = 30;

/** Checks what would break the page, not every field. */
function isQuestion(value: any): value is Question {
  const areTexts = (...values: unknown[]) => values.every((v) => typeof v === "string");
  const isAnswer = (answer: any) =>
    Array.isArray(answer?.conflicts) &&
    answer.conflicts.every(Boolean) &&
    Array.isArray(answer.passages) &&
    answer.passages.every((p: any) => areTexts(p?.content, p?.heading, p?.url));
  return (
    areTexts(value?.id, value?.question, value?.askedAt) &&
    (value.answer === null || isAnswer(value.answer)) &&
    (value.error === null || areTexts(value.error))
  );
}

function load(): Question[] {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "[]");
    if (!Array.isArray(stored)) return [];
    // Entries from before the app had languages are Turkish.
    return stored.filter(isQuestion).map((q) => ({ ...q, language: q.language ?? "tr" }));
  } catch {
    return [];
  }
}

function save(questions: Question[]) {
  // If the storage is full, the oldest questions are left out until the rest fits.
  for (let count = questions.length; count > 0; count--) {
    try {
      return localStorage.setItem(STORAGE_KEY, JSON.stringify(questions.slice(0, count)));
    } catch {
      // Try with fewer.
    }
  }
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    // No storage at all: the questions are kept until the page is closed.
  }
}

/** For comparing. The small form of I is i or ı, depending on the language, so all become i. */
const normalized = (question: string) =>
  question.trim().replace(/[Iİı]/g, "i").toLowerCase();

export function useQuestions() {
  const [questions, setQuestions] = useState(load); // the newest first
  const [draft, setDraft] = useState("");
  const [runningId, setRunningId] = useState<string | null>(null);
  const [unseenId, setUnseenId] = useState<string | null>(null);

  useEffect(() => save(questions), [questions]);

  // Without this, another open tab would bring back questions that were deleted here.
  useEffect(() => {
    const reload = (event: StorageEvent) => {
      if (event.key === STORAGE_KEY || event.key === null) setQuestions(load());
    };
    window.addEventListener("storage", reload);
    return () => window.removeEventListener("storage", reload);
  }, []);

  // A question that was deleted meanwhile is neither running nor unseen.
  const running = questions.find((q) => q.id === runningId) ?? null;
  const unseen = questions.find((q) => q.id === unseenId);

  /** The entry of the same question. An answer in another language is a different entry. */
  function find(question: string) {
    const same = questions.filter((q) => normalized(q.question) === normalized(question));
    return same.find((q) => q.language === currentLanguage()) ?? same.find((q) => !q.answer);
  }

  /** Sends the question. An entry with the same question is replaced. Returns the id. */
  function ask(text: string): string {
    const question = text.trim();
    const previous = find(question);
    const id = previous?.id ?? crypto.randomUUID();
    const entry: Question = {
      id,
      question,
      language: currentLanguage(),
      askedAt: new Date().toISOString(),
      answer: previous?.answer ?? null,
      error: null,
    };

    function finish(result: Partial<Question>) {
      setQuestions((all) => all.map((q) => (q.id === id ? { ...q, ...result } : q)));
      setRunningId((current) => (current === id ? null : current));
      setUnseenId(id);
    }

    setQuestions((all) => [entry, ...all.filter((q) => q.id !== id)].slice(0, MAX_QUESTIONS));
    setRunningId(id);
    setUnseenId(null);
    api.ask(question).then(
      (answer) => finish({ answer }),
      // An answer that stays also keeps its date.
      (e: Error) => finish({ ...(previous?.answer && previous), error: e.message }),
    );
    return id;
  }

  const news: AnswerNews = running ? "waiting" : unseen ? (unseen.error ? "failed" : "new") : null;

  return {
    questions,
    draft,
    setDraft,
    running,
    unseenId,
    news,
    find,
    ask,
    markSeen: () => setUnseenId(null),
    remove: (id: string) => setQuestions((all) => all.filter((q) => q.id !== id)),
    clear: () => setQuestions([]),
  };
}

export type Questions = ReturnType<typeof useQuestions>;
