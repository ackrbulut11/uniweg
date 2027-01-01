import { cleanup } from "@testing-library/react";
import { saveLanguage } from "./i18n";

// jsdom has no scrolling.
window.scrollTo = () => {};

// Most tests check the Turkish texts, language.test.tsx the other two.
beforeEach(() => saveLanguage("tr"));

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});
