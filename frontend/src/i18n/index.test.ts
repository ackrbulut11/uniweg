import { expect, test, vi } from "vitest";
import { de } from "./de";
import { en } from "./en";
import { type Text, currentLanguage, loadLanguage, locale, lowerCase, saveLanguage, t } from "./index";

test("the first visit is German", () => {
  localStorage.clear();
  expect(loadLanguage()).toBe("de");
});

test("the chosen language is kept in this browser", () => {
  saveLanguage("en");
  expect(currentLanguage()).toBe("en");
  expect(loadLanguage()).toBe("en");
  expect(document.documentElement.lang).toBe("en");
});

test("an unknown stored language does not break the app", () => {
  localStorage.setItem("uniweg.language", "xx");
  expect(loadLanguage()).toBe("de");
});

test("a browser without storage still changes the language", () => {
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
    throw new Error("blocked");
  });
  saveLanguage("en");
  expect(currentLanguage()).toBe("en");
  vi.restoreAllMocks();
});

test("translates and fills in the values", () => {
  expect(t("{count} gün", { count: 3 })).toBe("3 gün");
  saveLanguage("de");
  expect(t("{count} gün", { count: 3 })).toBe("3 Tage");
  expect(locale()).toBe("de-DE");
  saveLanguage("en");
  expect(t("{count} gün", { count: 3 })).toBe("3 days");
  expect(locale()).toBe("en-GB");
});

test("one and several have their own text, Turkish needs only one", () => {
  const text = "{count} alan";
  expect([1, 2, 0].map((count) => t(text, { count }))).toEqual(["1 alan", "2 alan", "0 alan"]);
  saveLanguage("de");
  expect([1, 2, 0].map((count) => t(text, { count }))).toEqual(["1 Fachgebiet", "2 Fachgebiete", "0 Fachgebiete"]);
  saveLanguage("en");
  expect([1, 2].map((count) => t(text, { count }))).toEqual(["1 subject area", "2 subject areas"]);
});

test("inside a sentence only German nouns keep their capital letter", () => {
  expect(lowerCase("İlk Gün")).toBe("ilk gün");
  saveLanguage("en");
  expect(lowerCase("Rolling admission")).toBe("rolling admission");
  saveLanguage("de");
  expect(lowerCase("Laufende Bewerbung")).toBe("Laufende Bewerbung");
});

test("every translation keeps the placeholders of the Turkish text", () => {
  // Placeholders, and the * around a part that is shown in bold or as a link.
  const marks = (text: string) => [...text.matchAll(/\{\w+\}|\*/g)].map(String).sort();
  for (const key of Object.keys(de) as Text[]) {
    for (const translation of [de[key], en[key]].flat()) {
      expect(marks(translation), key).toEqual(marks(key));
    }
  }
});

test("a text with a count has a singular and a plural where they differ", () => {
  // Without a pair, a noun after the number would be wrong for 1 or for 2.
  const same = (Object.keys(de) as Text[]).filter(
    (key) => key.includes("{count}") && typeof de[key] === "string",
  );
  expect(same).toEqual(["{count} belirsiz", "*{count}* belirsiz. En az bir şartı net değil.", "Onaylananları gizle ({count})", "Aramada çıkan diğer parçalar ({count})"]);
});
