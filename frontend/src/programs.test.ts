import { saveLanguage } from "./i18n";
import { daysLeft, daysText, statusText, tabOf } from "./programs";
import type { Check, ProgramResult, Status } from "./api";

const program = (...statuses: Status[]) =>
  ({
    status: statuses.at(-1),
    reason: "Bu program için henüz şart girilmedi.",
    checks: statuses.map((status, i) => ({ status, label: `Şart ${i + 1}` }) as Check),
  }) as ProgramResult;

test("days are counted by the calendar, not by hours", () => {
  const lateEvening = new Date(2027, 0, 2, 23, 30);
  expect(daysLeft("2027-01-03", lateEvening)).toBe(1);
  expect(daysLeft("2027-03-15", new Date(2027, 0, 2, 0, 5))).toBe(72);
  // The change to summer time takes an hour away, not a day.
  expect(daysLeft("2027-04-01", new Date(2027, 2, 1))).toBe(31);
  expect(daysLeft("2027-01-01", lateEvening)).toBe(-1);
});

test("the status says what is missing or how much is unclear", () => {
  expect(statusText(program("met"))).toBe("Tutuyor");
  expect(statusText(program("met", "unclear", "unclear"))).toBe("Belirsiz: 2 şart");
  expect(statusText(program("unclear", "missing", "eliminated"))).toBe("Eksik: Şart 2, Şart 3");
  expect(statusText({ ...program(), status: "unclear" })).toBe("Bu program için henüz şart girilmedi.");
});

test("the status and the days are in the chosen language", () => {
  vi.useFakeTimers({ toFake: ["Date"], now: new Date(2027, 0, 2, 12) });
  const due = {
    ...program("met", "unclear"),
    deadline: { date: "2027-01-03", is_estimate: false },
  };
  expect([statusText(due), daysText(due)]).toEqual(["Belirsiz: 1 şart", "1 gün"]);
  saveLanguage("de");
  expect([statusText(due), daysText(due)]).toEqual(["Unklar: 1 Voraussetzung", "1 Tag"]);
  saveLanguage("en");
  expect([statusText(due), daysText(due)]).toEqual(["Unclear: 1 requirement", "1 day"]);
  expect(statusText(program("met", "unclear", "unclear"))).toBe("Unclear: 2 requirements");
  vi.useRealTimers();
});

test("a program is in the tab of its status, and may be one requirement away", () => {
  expect(tabOf.open(program("met", "unclear"))).toBe(true);
  expect(tabOf.met(program("met", "unclear"))).toBe(false);
  expect(tabOf.one(program("unclear", "missing"))).toBe(true);
  expect(tabOf.one(program("missing", "eliminated"))).toBe(false);
  expect(tabOf.open(program("unclear", "missing"))).toBe(false);
});
