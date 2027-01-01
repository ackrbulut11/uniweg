import { useEffect, useState, type SetStateAction } from "react";
import { Route, Routes, useLocation } from "react-router";
import type { Trial } from "./explore";
import { AskPage } from "./pages/AskPage";
import { ExplorePage } from "./pages/ExplorePage";
import { ProfilePage } from "./pages/ProfilePage";
import { ResultsPage } from "./pages/ResultsPage";
import { ReviewPage } from "./pages/ReviewPage";
import { useProfile, type ProfileForm } from "./profile";
import { Page, useCatalog } from "./ui";

export function App() {
  const { catalog, error } = useCatalog();
  const [profile, setProfile] = useProfile();
  // Values tried with the sliders. They are never saved.
  const [trial, setTrial] = useState<Trial>({});

  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  if (!catalog) {
    return (
      <Page>
        <h1>{error ? "Açılamadı" : "Yükleniyor"}</h1>
        {error && <p role="alert">{error}</p>}
      </Page>
    );
  }

  // The positions of a trial belong to the profile they were chosen for.
  const changeProfile = (change: SetStateAction<ProfileForm>) => {
    setProfile(change);
    setTrial({});
  };
  const shared = { catalog, profile, trial, setTrial };
  return (
    <Routes>
      <Route
        path="/"
        element={<ProfilePage catalog={catalog} profile={profile} setProfile={changeProfile} />}
      />
      <Route path="/programlar" element={<ResultsPage {...shared} />} />
      <Route path="/kesfet" element={<ExplorePage {...shared} />} />
      <Route path="/soru" element={<AskPage />} />
      <Route path="/onay" element={<ReviewPage />} />
      <Route
        path="*"
        element={
          <Page>
            <h1>Sayfa yok</h1>
          </Page>
        }
      />
    </Routes>
  );
}
