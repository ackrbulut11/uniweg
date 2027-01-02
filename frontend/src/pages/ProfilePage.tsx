import { useState, type Dispatch, type SetStateAction } from "react";
import { Link } from "react-router";
import type { Catalog, DegreeKey } from "../api";
import { t, type Text } from "../i18n";
import {
  applyGradeSystem,
  chooseHomeUniversity,
  emptyProfile,
  estimateGermanGrade,
  formatNumber,
  SECTION_LABELS,
  SECTIONS,
  toApiProfile,
  type ProfileForm,
  type Scores,
} from "../profile";
import { isOpen } from "../programs";
import { Sentence } from "../Sentence";
import { Choice, Field, Page, Row, showDetail } from "../ui";
import { useRanks } from "../useRanks";

interface Props {
  catalog: Catalog;
  profile: ProfileForm;
  setProfile: Dispatch<SetStateAction<ProfileForm>>;
}

type Topic = "degree" | "education" | "research" | "german" | "english" | "ects" | "fees";

const TOPICS: Record<DegreeKey, Topic[]> = {
  bachelor: ["degree", "education", "german", "english", "fees"],
  master: ["degree", "education", "german", "english", "ects", "fees"],
  doctorate: ["degree", "education", "research", "german", "english", "fees"],
};

const EDUCATION_LABELS: Record<DegreeKey, Text> = {
  bachelor: "Lise",
  master: "Lisans",
  doctorate: "Lisans ve master",
};

const CEFR = ["A1", "A2", "B1", "B2", "C1", "C2"];

const englishTests = () => ({
  toefl_ibt_120: t("TOEFL iBT, 0-120 ölçeği"),
  toefl_ibt_6: t("TOEFL iBT, 1-6 ölçeği"),
  ielts: "IELTS",
  cefr: t("Seviye belgesi"),
});

const FEE_LIMITS: ProfileForm["maxTuition"][] = ["0", "300", "500", "1000", ""];

function feeLabel(amount: ProfileForm["maxTuition"]): string {
  if (amount === "") return t("Fark etmez");
  return amount === "0" ? t("Ücretsiz") : t("{amount} €", { amount });
}

export function ScoreInputs(props: { scores: Scores; onChange: (scores: Scores) => void }) {
  const points = [["0", t("3 altı")], ["3", "3"], ["4", "4"], ["5", "5"]] as const;
  return (
    <div className="form">
      {SECTIONS.map((section) => (
        <Choice
          key={section}
          label={t(SECTION_LABELS[section])}
          value={props.scores[section]}
          options={points}
          onChange={(score) => props.onChange({ ...props.scores, [section]: score })}
        />
      ))}
    </div>
  );
}

/** The converted grade as text, or null if there is nothing to convert. */
function germanGradeOf(profile: ProfileForm): string | null {
  const grade = profile.grades[profile.degree];
  const estimate = grade.system === "de" ? null : estimateGermanGrade(grade);
  return estimate === null ? null : formatNumber(estimate);
}

/** What the left column shows for each topic: value and small text. */
function summary(topic: Topic, profile: ProfileForm, catalog: Catalog): [string, string] {
  const grade = profile.grades[profile.degree].value || t("Girilmedi");
  const home = catalog.home_universities.find((u) => u.id === profile.homeUniversity);
  const field = profile.department || catalog.study_fields[profile.studyField];
  switch (topic) {
    case "degree":
      return [catalog.degrees.find((d) => d.key === profile.degree)!.label, catalog.intake_label];
    case "education": {
      const estimate = germanGradeOf(profile);
      const german = estimate && t("Alman notu {grade}", { grade: estimate });
      if (profile.degree === "bachelor") {
        const school = [german, profile.diplomaType, profile.schoolCountry];
        return [grade, school.filter(Boolean).join(", ")];
      }
      const ects = profile.totalEcts && t("{ects} AKTS", { ects: profile.totalEcts });
      const parts =
        profile.degree === "master"
          ? [german, home?.short_name ?? profile.universityName, field, ects]
          : [german, field, catalog.study_fields[profile.masterField]];
      return [grade, parts.filter(Boolean).join(", ")];
    }
    case "research": {
      const supervisor = { "": "Girilmedi", yes: "Danışman var", no: "Danışman yok" } as const;
      return [t(supervisor[profile.hasSupervisor]), profile.researchTopic];
    }
    case "german":
      if (profile.germanTest === "testdaf") {
        const scores = SECTIONS.map((s) => profile.testdaf[s]);
        const shown = scores.map((s) => (s === "" ? "?" : s === "0" ? "<3" : s));
        return [shown.join(", "), t("TestDaF: okuma, dinleme, yazma, konuşma")];
      }
      if (profile.germanTest === "dsh") return [`DSH-${profile.dshLevel}`, ""];
      if (profile.germanTest === "cefr") return [profile.germanLevel, t("Seviye belgesi")];
      return [t("Belge yok"), ""];
    case "english":
      if (profile.englishTest === "") return [t("Belge yok"), ""];
      return [
        profile.englishTest === "cefr"
          ? profile.englishLevel
          : profile.englishScore || t("Girilmedi"),
        englishTests()[profile.englishTest],
      ];
    case "ects": {
      const filled = Object.entries(profile.subjectEcts).filter(([, value]) => value.trim());
      return [
        filled.length ? t("{count} alan", { count: filled.length }) : t("Girilmedi"),
        filled.map(([area, value]) => `${catalog.subject_areas[area] ?? area} ${value}`).join(", "),
      ];
    }
    case "fees": {
      const citizenship = {
        "": "Vatandaşlık girilmedi",
        yes: "AB vatandaşı",
        no: "AB dışı",
      } as const;
      return [feeLabel(profile.maxTuition), t(citizenship[profile.euCitizen])];
    }
  }
}

export function ProfilePage({ catalog, profile, setProfile }: Props) {
  const [topic, setTopic] = useState<Topic>("degree");
  const topics = TOPICS[profile.degree];
  const current = topics.includes(topic) ? topic : "degree";
  const labels: Record<Topic, string> = {
    degree: t("Hedef"),
    education: t(EDUCATION_LABELS[profile.degree]),
    research: t("Araştırma"),
    german: t("Almanca"),
    english: t("İngilizce"),
    ects: t("Alan AKTS'si"),
    fees: t("Ücret"),
  };
  const { profile: request, problems } = toApiProfile(profile, catalog);
  const programs = useRanks([request]).results?.[0]?.programs;

  return (
    <Page
      left={
        <>
          <h1>{t("Profilin")}</h1>
          <p className="lead">
            {t(
              "Yazdıkların yalnızca bu tarayıcıda saklanır. Sıralama için gereken değerler, isimsiz olarak gönderilir.",
            )}
          </p>
          <ul className="rows">
            {topics.map((key) => {
              const [value, detail] = summary(key, profile, catalog);
              return (
                <Row
                  key={key}
                  name={labels[key]}
                  value={value}
                  detail={detail}
                  selected={key === current}
                  onSelect={() => {
                    setTopic(key);
                    showDetail();
                  }}
                />
              );
            })}
          </ul>
        </>
      }
    >
      <section className="card">
        <h2>{labels[current]}</h2>
        <TopicForm
          topic={current}
          catalog={catalog}
          profile={profile}
          setProfile={setProfile}
          problems={problems}
        />
        {problems.length > 0 && (
          <p className="notice" role="status">
            {t("Şunlar okunamadı, sıralamada kullanılmaz: {problems}.", {
              problems: problems.join("; "),
            })}
          </p>
        )}
      </section>
      <section className="strip">
        {programs && (
          <p>
            <Sentence
              text={t("*{count}* / {total} program bu profille açık olabilir.", {
                count: programs.filter(isOpen).length,
                total: programs.length,
              })}
              part={(number) => <b>{number}</b>}
            />
          </p>
        )}
        <div className="buttons">
          <Link className="button primary" to="/programlar">
            {t("Programları karşılaştır")}
          </Link>
          <Link className="button" to="/kesfet">
            {t("Keşfet’te dene")}
          </Link>
        </div>
      </section>
      <button
        type="button"
        className="button quiet"
        onClick={() => {
          if (window.confirm(t("Bu tarayıcıdaki profilin silinsin mi?"))) setProfile(emptyProfile);
        }}
      >
        {t("Profili sil")}
      </button>
    </Page>
  );
}

interface TopicProps extends Props {
  topic: Topic;
  problems: string[];
}

function TopicForm({ topic, catalog, profile, setProfile, problems }: TopicProps) {
  const set = (change: Partial<ProfileForm>) => setProfile((p) => ({ ...p, ...change }));
  // An empty field is not marked, it may just not be filled in yet.
  const isUnread = (problem: string, value: string) =>
    (value.trim() !== "" && problems.includes(problem)) || undefined;
  /** problem: for a number, how toApiProfile names the field when it cannot be read. */
  const text = (key: keyof ProfileForm, label: string, problem?: string) => (
    <Field label={label}>
      <input
        value={profile[key] as string}
        inputMode={problem ? "decimal" : undefined}
        aria-invalid={problem ? isUnread(problem, profile[key] as string) : undefined}
        onChange={(e) => set({ [key]: e.target.value })}
      />
    </Field>
  );
  const select = (key: keyof ProfileForm, label: string, options: [string, string][]) => (
    <Field label={label}>
      <select
        value={profile[key] as string}
        onChange={(e) => set({ [key]: e.target.value })}
      >
        {options.map(([value, name]) => (
          <option key={value} value={value}>
            {name}
          </option>
        ))}
      </select>
    </Field>
  );
  const choice = (key: keyof ProfileForm, label: string, options: [string, string][]) => (
    <Choice
      label={label}
      value={profile[key] as string}
      options={options}
      onChange={(value) => set({ [key]: value })}
    />
  );
  const yesNo: [string, string][] = [
    ["yes", t("Evet")],
    ["no", t("Hayır")],
    ["", t("Boş")],
  ];
  const fields: [string, string][] = [["", t("Seç")], ...Object.entries(catalog.study_fields)];
  const levels = CEFR.map((level): [string, string] => [level, level]);

  const gradeInputs = (label: string) => {
    const grade = profile.grades[profile.degree];
    const german = germanGradeOf(profile);
    const setGrade = (change: Partial<typeof grade>) =>
      set({ grades: { ...profile.grades, [profile.degree]: { ...grade, ...change } } });
    return (
      <>
        <Field label={label}>
          <input
            value={grade.value}
            inputMode="decimal"
            aria-invalid={isUnread(t("Not ortalaması veya not sistemi"), grade.value)}
            onChange={(e) => setGrade({ value: e.target.value })}
          />
        </Field>
        <Field label={t("Hangi not sistemi?")}>
          <select
            value={grade.system}
            onChange={(e) => setGrade(applyGradeSystem(grade, e.target.value, catalog))}
          >
            {catalog.grade_systems.map((system) => (
              <option key={system.id} value={system.id}>
                {system.label}
              </option>
            ))}
            <option value="other">{t("Başka")}</option>
          </select>
        </Field>
        <Field label={t("En iyi not")}>
          <input
            value={grade.best}
            inputMode="decimal"
            onChange={(e) => setGrade({ best: e.target.value })}
          />
        </Field>
        <Field label={t("Geçme notu")}>
          <input
            value={grade.passing}
            inputMode="decimal"
            onChange={(e) => setGrade({ passing: e.target.value })}
          />
        </Field>
        {german && (
          <p className="converted" role="status">
            <Sentence
              text={t(
                "*Alman notuyla yaklaşık {grade}* (Bavyera formülü, kesin hesabı üniversite yapar)",
                { grade: german },
              )}
              part={(result) => <b>{result}</b>}
            />
          </p>
        )}
      </>
    );
  };

  switch (topic) {
    case "degree":
      return (
        <fieldset className="choices">
          <legend>{t("Almanya'da hangi dereceye başvuracaksın?")}</legend>
          {catalog.degrees.map((degree) => (
            <label key={degree.key}>
              <input
                type="radio"
                name="degree"
                checked={profile.degree === degree.key}
                onChange={() => set({ degree: degree.key })}
              />
              <span>
                {degree.label}
                <small>
                  {degree.program_count
                    ? t("{count} program kayıtlı", { count: degree.program_count })
                    : t("Bu derecede henüz program yok")}
                </small>
              </span>
            </label>
          ))}
        </fieldset>
      );

    case "education":
      if (profile.degree === "bachelor") {
        return (
          <div className="form">
            {text("schoolCountry", t("Diplomanın ülkesi"))}
            {text("diplomaType", t("Diploma türü"))}
            {gradeInputs(t("Lise notu"))}
            {text("entranceExam", t("Üniversite sınavı veya yerleştirme"))}
          </div>
        );
      }
      if (profile.degree === "doctorate") {
        return (
          <div className="form">
            {select("studyField", t("Lisans alanı"), fields)}
            {select("masterField", t("Master alanı"), fields)}
            {gradeInputs(t("Master notu (GPA)"))}
          </div>
        );
      }
      return <MasterEducation {...{ catalog, profile, setProfile, text, select, choice, gradeInputs, fields, yesNo }} />;

    case "research":
      return (
        <div className="form">
          {text("researchTopic", t("Araştırma konusu (gönderilmez)"))}
          {choice("hasSupervisor", t("Danışman buldun mu?"), yesNo)}
        </div>
      );

    case "german":
      return (
        <>
          <div className="form">
            {select("germanTest", t("Belge"), [
              ["", t("Almanca belgem yok")],
              ["testdaf", "TestDaF"],
              ["dsh", "DSH"],
              ["cefr", t("telc, Goethe, ÖSD (seviye belgesi)")],
            ])}
            {profile.germanTest === "dsh" &&
              choice("dshLevel", t("DSH sonucu"), [["1", "DSH-1"], ["2", "DSH-2"], ["3", "DSH-3"]])}
            {profile.germanTest === "cefr" && choice("germanLevel", t("Seviye"), levels)}
          </div>
          {profile.germanTest === "testdaf" && (
            <>
              <p>{t("Sonucunu bölüm bölüm yaz, bazı okullar her bölüme ayrı bakıyor.")}</p>
              <ScoreInputs scores={profile.testdaf} onChange={(testdaf) => set({ testdaf })} />
              <p>
                <Sentence
                  text={t(
                    "Daha yüksek bir sonucun neyi değiştireceğini *Keşfet sayfasında* deneyebilirsin.",
                  )}
                  part={(name) => <Link to="/kesfet">{name}</Link>}
                />
              </p>
            </>
          )}
        </>
      );

    case "english":
      return (
        <div className="form">
          {select("englishTest", t("Belge"), [
            ["", t("İngilizce belgem yok")],
            ...(Object.entries(englishTests()) as [string, string][]),
          ])}
          {profile.englishTest === "cefr" && choice("englishLevel", t("Seviye"), levels)}
          {profile.englishTest !== "" &&
            profile.englishTest !== "cefr" &&
            text("englishScore", t("Toplam puan"), t("İngilizce puanı"))}
        </div>
      );

    case "ects":
      return (
        <>
          <p>{t("İsteğe bağlı. Boş bıraktığın alanın şartı “belirsiz” çıkar.")}</p>
          <div className="form">
            {Object.entries(catalog.subject_areas).map(([area, label]) => (
              <Field key={area} label={label}>
                <input
                  inputMode="numeric"
                  value={profile.subjectEcts[area] ?? ""}
                  aria-invalid={isUnread(
                    t("{area} AKTS", { area: label }),
                    profile.subjectEcts[area] ?? "",
                  )}
                  onChange={(e) =>
                    set({ subjectEcts: { ...profile.subjectEcts, [area]: e.target.value } })
                  }
                />
              </Field>
            ))}
          </div>
        </>
      );

    case "fees":
      return (
        <>
          <div className="form">
            {choice("euCitizen", t("AB vatandaşı mısın?"), yesNo)}
            {choice(
              "maxTuition",
              t("Dönem başına en çok ne ödersin?"),
              FEE_LIMITS.map((limit) => [limit, feeLabel(limit)]),
            )}
          </div>
          <p className="muted small">
            {t(
              "Senden daha fazla ücret alan programlar elenir. Dönem katkı payı ücret sayılmaz.",
            )}
          </p>
        </>
      );
  }
}

interface EducationProps extends Props {
  text: (key: keyof ProfileForm, label: string, problem?: string) => React.ReactNode;
  select: (key: keyof ProfileForm, label: string, options: [string, string][]) => React.ReactNode;
  choice: (key: keyof ProfileForm, label: string, options: [string, string][]) => React.ReactNode;
  gradeInputs: (label: string) => React.ReactNode;
  fields: [string, string][];
  yesNo: [string, string][];
}

function MasterEducation(props: EducationProps) {
  const { catalog, profile, setProfile, text, select, choice, gradeInputs, fields, yesNo } = props;
  const home = catalog.home_universities.find((u) => u.id === profile.homeUniversity);
  return (
    <div className="form">
      <Field label={t("Üniversite")}>
        <select
          value={profile.homeUniversity}
          onChange={(e) => setProfile((p) => chooseHomeUniversity(p, e.target.value, catalog))}
        >
          <option value="">{t("Başka bir üniversite")}</option>
          {catalog.home_universities.map((university) => (
            <option key={university.id} value={university.id}>
              {university.name}
            </option>
          ))}
        </select>
      </Field>
      {home ? (
        select("department", t("Bölüm"), [
          ["", t("Seç")],
          ...home.departments.map((d): [string, string] => [d.name, d.name]),
        ])
      ) : (
        <>
          {text("universityName", t("Üniversitenin adı (gönderilmez)"))}
          {select("studyField", t("Lisans alanı"), fields)}
        </>
      )}
      {gradeInputs(t("Not ortalaması (GPA)"))}
      {text("totalEcts", t("Mezuniyette toplam AKTS"), t("Toplam AKTS"))}
      {choice("degreeCompleted", t("Mezun oldun mu?"), yesNo)}
      {profile.degreeCompleted !== "yes" &&
        text("currentEcts", t("Şu ana kadar aldığın AKTS"), t("Şu anki AKTS"))}
    </div>
  );
}
