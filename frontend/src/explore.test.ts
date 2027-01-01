import { catalog } from "./fixtures";
import { applyTrial, chooseTest, labelOf, move, nextPosition, slidersFor, typeGrade } from "./explore";
import { emptyProfile, toApiProfile, type ProfileForm } from "./profile";

const grades = {
  ...emptyProfile.grades,
  master: { value: "3,2", system: "tr_4", best: "4", passing: "2" },
};

function setUp(change: Partial<ProfileForm>) {
  const form = { ...emptyProfile, ...change };
  const { profile } = toApiProfile(form, catalog);
  const sliders = slidersFor(profile, form, catalog);
  return { profile, sliders, slider: (key: string) => sliders.find((s) => s.key === key)! };
}

test("without a trial the profile is sent unchanged", () => {
  const { profile, sliders } = setUp({ grades, germanTest: "dsh", onlyFree: true });
  expect(applyTrial(profile, sliders, {})).toEqual(profile);
});

test("a slider starts at the value of the profile, and right is always better", () => {
  const { slider } = setUp({ grades, subjectEcts: { mathematics: "37" }, onlyFree: true });
  expect(slider("grade").ownLabel).toBe("2,2");
  expect(slider("grade").options[slider("grade").own!]!.label).toBe("2,2");
  expect(slider("grade").options[0]!.label).toBe("4,0");
  // 37 is between two steps. The profile keeps its own number, the slider stands below it.
  expect(slider("mathematics").ownLabel).toBe("37 AKTS");
  expect(slider("mathematics").options[slider("mathematics").own!]!.label).toBe("36 AKTS");
  expect(slider("only_free").own).toBe(0);
});

test("a grade between two steps starts at the worse one", () => {
  const between = { ...grades, master: { ...grades.master, value: "3,18" } }; // 2.23
  const { slider } = setUp({ grades: between });
  expect(slider("grade").ownLabel).toBe("2,23");
  expect(slider("grade").options[slider("grade").own!]!.label).toBe("2,3");
});

test("the language sliders stay with the certificate of the profile", () => {
  const testdaf = { reading: "4", listening: "3", writing: "4", speaking: "3" };
  const own = setUp({ germanTest: "testdaf", testdaf, englishTest: "ielts", englishScore: "7" });
  expect(own.slider("german").ownLabel).toBe("TestDaF 4, 3, 4, 3");
  const goal = own.slider("german").own! + 1;
  const trial = applyTrial(own.profile, own.sliders, { german: goal });
  expect(trial.german).toEqual({ test: "testdaf", reading: 4, listening: 4, writing: 4, speaking: 4 });
  expect(trial.english).toEqual(own.profile.english);

  const dsh = setUp({ germanTest: "dsh", dshLevel: "1" });
  const better = applyTrial(dsh.profile, dsh.sliders, { german: dsh.slider("german").own! + 1 });
  expect(better.german).toEqual({ test: "dsh", level: 2 });
});

test("a trial changes only its own value", () => {
  const { profile, sliders, slider } = setUp({
    grades,
    subjectEcts: { mathematics: "12" },
    onlyFree: true,
  });
  const trial = applyTrial(profile, sliders, { mathematics: slider("mathematics").own! + 1, only_free: 1 });
  expect(trial).toEqual({ ...profile, only_free: false, subject_ects: { mathematics: 18 } });
});

test("missing entries are named, and a degree shows only its own sliders", () => {
  const master = setUp({});
  expect(master.slider("grade")).toMatchObject({ own: null, ownLabel: "Girilmedi" });
  expect(master.slider("german")).toMatchObject({ own: 0, ownLabel: "Belge yok" });
  expect(master.slider("mathematics")).toMatchObject({ own: null, ownLabel: "Girilmedi" });
  expect(setUp({ degree: "bachelor" }).sliders.map((s) => s.key)).toEqual(["german", "english", "only_free"]);
  expect(setUp({ degree: "doctorate" }).sliders.map((s) => s.key)).toEqual(["grade", "german", "english"]);
});

test("a typed Turkish grade is sent as it is and shown as a German grade", () => {
  const { profile, sliders, slider } = setUp({ grades });
  const trial = typeGrade(slider("grade"), {}, { value: 3.15, best: 4, passing: 2 });
  // The backend converts it itself, so nothing is rounded on the way.
  expect(applyTrial(profile, sliders, trial).grade).toEqual({ value: 3.15, best: 4, passing: 2 });
  expect(labelOf(slider("grade"), trial)).toBe("2,28");
  expect(slider("grade").options[nextPosition(slider("grade"), trial)!]!.label).toBe("2,0");

  // Moving the slider replaces the typed grade.
  const moved = move(slider("grade"), trial, 0);
  expect(applyTrial(profile, sliders, moved).grade).toEqual({ value: 4, best: 1, passing: 4 });
  expect(labelOf(slider("grade"), moved)).toBe("4,0");
});

test("another test can be tried without converting the own certificate", () => {
  const form = { ...emptyProfile, germanTest: "dsh", dshLevel: "2" } as const;
  const { profile } = toApiProfile(form, catalog);
  const sliders = slidersFor(profile, form, catalog, { germanTest: "cefr" });
  const german = sliders.find((s) => s.key === "german")!;
  // DSH-2 has no place among the levels, so nothing is claimed about it.
  expect(german).toMatchObject({ test: "cefr", own: null, ownLabel: "DSH-2" });
  expect(nextPosition(german, { germanTest: "cefr" })).toBeNull();
  expect(applyTrial(profile, sliders, { germanTest: "cefr" })).toEqual(profile);

  const c1 = german.options.findIndex((option) => option.label === "C1 belgesi");
  const trial = move(german, { germanTest: "cefr" }, c1);
  expect(applyTrial(profile, sliders, trial).german).toEqual({ test: "cefr", level: "C1" });
});

test("choosing a test ends the trial of the other test", () => {
  const { slider } = setUp({});
  const trial = chooseTest(slider("english"), { english: 3, grade: 5 }, "toefl_ibt_120");
  expect(trial).toEqual({ grade: 5, englishTest: "toefl_ibt_120" });
});

test("TOEFL points are exact, one step better means five points", () => {
  const { slider } = setUp({ englishTest: "toefl_ibt_120", englishScore: "83" });
  const toefl = slider("english");
  expect(toefl.options[toefl.own!]!.label).toBe("TOEFL 83");
  expect(toefl.options[nextPosition(toefl, {})!]!.label).toBe("TOEFL 88");
});
