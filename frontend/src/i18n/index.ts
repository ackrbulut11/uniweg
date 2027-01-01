// The language of the interface. The code contains the Turkish text, de.ts and en.ts the
// other two. t() accepts only texts that are in de.ts, so a forgotten one does not compile.

import { de } from "./de";
import { en } from "./en";

export type Text = keyof typeof de;
export type Translation = string | readonly [one: string, other: string];
export type Language = "de" | "en" | "tr";

/** In the order of the menu. The first one is what a new visitor sees. */
export const LANGUAGES: { key: Language; name: string; locale: string }[] = [
  { key: "de", name: "Deutsch", locale: "de-DE" },
  { key: "en", name: "English", locale: "en-GB" },
  { key: "tr", name: "Türkçe", locale: "tr-TR" },
];

const STORAGE_KEY = "uniweg.language";
const find = (key: string | null) => LANGUAGES.find((language) => language.key === key);

export function loadLanguage(): Language {
  let stored: string | null = null;
  try {
    stored = localStorage.getItem(STORAGE_KEY);
  } catch {
    // Storage is blocked: start with the first language.
  }
  return (find(stored) ?? LANGUAGES[0]).key;
}

let current = loadLanguage();
document.documentElement.lang = current;

export const currentLanguage = () => current;
export const locale = () => find(current)!.locale;

/** Only changes what t() returns; App keeps the language as state to draw the page again. */
export function saveLanguage(language: Language) {
  current = language;
  document.documentElement.lang = language;
  try {
    localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // The choice then lasts until the page is closed.
  }
}

/** For a text inside a sentence. German nouns stay capitalised. */
export const lowerCase = (text: string) =>
  current === "de" ? text : text.toLocaleLowerCase(locale());

/** A pair holds the text for a {count} of one and the text for every other count. */
export function t(text: Text, values: Record<string, string | number> = {}): string {
  const found: Translation = current === "tr" ? text : { de, en }[current][text];
  const translated = typeof found === "string" ? found : found[values.count === 1 ? 0 : 1];
  return translated.replace(/\{(\w+)\}/g, (whole, name) => String(values[name] ?? whole));
}
