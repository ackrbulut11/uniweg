import { Route, Routes } from "react-router";
import { AskPage } from "./pages/AskPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ResultsPage } from "./pages/ResultsPage";
import { ReviewPage } from "./pages/ReviewPage";
import { useProfile } from "./profile";
import { Page, useCatalog } from "./ui";

export function App() {
  const { catalog, error } = useCatalog();
  const [profile, setProfile] = useProfile();

  if (!catalog) {
    return (
      <Page left={<h1>{error ? "Açılamadı" : "Yükleniyor"}</h1>}>
        {error && <p role="alert">{error}</p>}
      </Page>
    );
  }
  return (
    <Routes>
      <Route
        path="/"
        element={<ProfilePage catalog={catalog} profile={profile} setProfile={setProfile} />}
      />
      <Route path="/sonuclar" element={<ResultsPage catalog={catalog} profile={profile} />} />
      <Route path="/soru" element={<AskPage />} />
      <Route path="/onay" element={<ReviewPage />} />
      <Route path="*" element={<Page left={<h1>Sayfa yok</h1>}>{null}</Page>} />
    </Routes>
  );
}
