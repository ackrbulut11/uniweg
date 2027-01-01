import { catalog } from "./fixtures";
import { applyTrial, slidersFor } from "./explore";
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
