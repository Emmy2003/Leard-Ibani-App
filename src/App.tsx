import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ReactNode, Suspense, lazy, useEffect } from "react";
import { bootstrap, useAppState, validateSession } from "./api";
import Layout from "./components/Layout";
import Splash from "./pages/Splash";
import Auth from "./pages/Auth";

/*
  Only the first screens are in the main download. Everything else loads when it is opened, and the
  big pieces (the 2,500 word library, the fishing game) stay out of the way until they are needed.
*/
const StoryIntro = lazy(() => import("./pages/StoryIntro"));
const Forgot = lazy(() => import("./pages/Forgot"));
const OAuthCallback = lazy(() => import("./pages/OAuthCallback"));
const Verify = lazy(() => import("./pages/Verify"));
const Name = lazy(() => import("./pages/Name"));
const ChoosePath = lazy(() => import("./pages/ChoosePath"));
const Setup = lazy(() => import("./pages/Setup"));
const Home = lazy(() => import("./pages/Home"));
const WordOfDay = lazy(() => import("./pages/WordOfDay"));
const Lesson = lazy(() => import("./pages/Lesson"));
const Stories = lazy(() => import("./pages/Stories"));
const Story = lazy(() => import("./pages/Story"));
const Library = lazy(() => import("./pages/Library"));
const Videos = lazy(() => import("./pages/Videos"));
const Watch = lazy(() => import("./pages/Watch"));
const Games = lazy(() => import("./pages/Games"));
const FishingGame = lazy(() => import("./games/FishingGame"));
const MatchGame = lazy(() => import("./games/MatchGame"));
const ListenGame = lazy(() => import("./games/ListenGame"));
const SpellGame = lazy(() => import("./games/SpellGame"));
const HistoryGame = lazy(() => import("./games/HistoryGame"));
const Profile = lazy(() => import("./pages/Profile"));
const Settings = lazy(() => import("./pages/Settings"));
const Legal = lazy(() => import("./pages/Legal"));
const NotFound = lazy(() => import("./pages/NotFound"));

/** Signed in, verified, and named. Anything missing sends the learner to that step. */
function RequireUser({ children, ready = true }: { children: ReactNode; ready?: boolean }) {
  const { user } = useAppState();
  if (!user) return <Navigate to="/" replace />;
  if (ready && !user.guest && !user.verified) return <Navigate to="/verify" replace />;
  if (ready && !user.preferredName) return <Navigate to="/name" replace />;
  return <>{children}</>;
}
const Gate = ({ children }: { children: ReactNode }) => <RequireUser>{children}</RequireUser>;

const Loading = () => (
  <div role="status" aria-live="polite" style={{ padding: 32, textAlign: "center" }} className="muted">
    Loading…
  </div>
);

export default function App() {
  useEffect(() => {
    // Check the saved login is still good, then fetch lessons and progress from the server.
    validateSession().finally(bootstrap);
  }, []);
  return (
    <BrowserRouter>
      <Suspense fallback={<Loading />}>
        <Routes>
          <Route path="/" element={<Splash />} />
          <Route path="/story" element={<StoryIntro />} />
          <Route path="/signup" element={<Auth mode="signup" />} />
          <Route path="/login" element={<Auth mode="login" />} />
          <Route path="/auth/callback" element={<OAuthCallback />} />
          <Route path="/forgot" element={<Forgot />} />
          <Route path="/verify" element={<Verify />} />
          <Route path="/name" element={<RequireUser ready={false}><Name /></RequireUser>} />
          <Route path="/path" element={<Gate><ChoosePath /></Gate>} />
          <Route path="/setup" element={<Gate><Setup /></Gate>} />

          <Route element={<Gate><Layout /></Gate>}>
            <Route path="/home" element={<Home />} />
            <Route path="/word" element={<WordOfDay />} />
            <Route path="/lesson/:id" element={<Lesson />} />
            <Route path="/stories" element={<Stories />} />
            <Route path="/stories/:id" element={<Story />} />
            <Route path="/library" element={<Library />} />
            <Route path="/videos" element={<Videos />} />
            <Route path="/videos/:id" element={<Watch />} />
            <Route path="/games" element={<Games />} />
            <Route path="/games/fishing" element={<FishingGame />} />
            <Route path="/games/match" element={<MatchGame />} />
            <Route path="/games/listen" element={<ListenGame />} />
            <Route path="/games/spell" element={<SpellGame />} />
            <Route path="/games/history" element={<HistoryGame />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/settings" element={<Settings />} />
          </Route>
          <Route path="/terms" element={<Legal kind="terms" />} />
          <Route path="/privacy" element={<Legal kind="privacy" />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
