import { useEffect, useState, type SetStateAction } from "react";
import { Route, Routes, useLocation } from "react-router";
import type { Trial } from "./explore";
import { currentLanguage, saveLanguage, t, type Language } from "./i18n";
import { AskPage } from "./pages/AskPage";
import { ExplorePage } from "./pages/ExplorePage";
import { ProfilePage } from "./pages/ProfilePage";
import { ResultsPage } from "./pages/ResultsPage";
import { ReviewPage } from "./pages/ReviewPage";
import { useProfile, type ProfileForm } from "./profile";
import { useQuestions } from "./questions";
import { AnswerNewsContext, ChooseLanguageContext, Page, useCatalog } from "./ui";

export function App() {
  const [language, setLanguage] = useState(currentLanguage);
  const { catalog, error } = useCatalog(language);
  const [profile, setProfile] = useProfile();
  const questions = useQuestions();
  // Values tried with the sliders. They are never saved.
  const [trial, setTrial] = useState<Trial>({});

  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  // t() reads the saved language, the state draws the page again.
  const chooseLanguage = (next: Language) => {
    saveLanguage(next);
    setLanguage(next);
  };

  if (!catalog) {
    return (
      <ChooseLanguageContext value={chooseLanguage}>
        <Page>
          <h1>{error ? t("Açılamadı") : t("Yükleniyor")}</h1>
          {error && <p role="alert">{error}</p>}
        </Page>
      </ChooseLanguageContext>
    );
  }

  // The positions of a trial belong to the profile they were chosen for.
  const changeProfile = (change: SetStateAction<ProfileForm>) => {
    setProfile(change);
    setTrial({});
  };
  const shared = { catalog, profile, trial, setTrial };
  return (
    <ChooseLanguageContext value={chooseLanguage}>
      <AnswerNewsContext value={questions.news}>
        <Routes>
          <Route
            path="/"
            element={<ProfilePage catalog={catalog} profile={profile} setProfile={changeProfile} />}
          />
          <Route path="/programlar" element={<ResultsPage {...shared} />} />
          <Route path="/kesfet" element={<ExplorePage {...shared} />} />
          <Route path="/soru" element={<AskPage {...questions} />} />
          <Route path="/onay" element={<ReviewPage />} />
          <Route
            path="*"
            element={
              <Page>
                <h1>{t("Sayfa yok")}</h1>
              </Page>
            }
          />
        </Routes>
      </AnswerNewsContext>
    </ChooseLanguageContext>
  );
}
