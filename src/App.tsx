import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ReactNode, useEffect } from "react";
import { useAppState, validateSession } from "./api";
import Layout from "./components/Layout";
import Splash from "./pages/Splash";
import StoryIntro from "./pages/StoryIntro";
import Auth from "./pages/Auth";
import Forgot from "./pages/Forgot";
import OAuthCallback from "./pages/OAuthCallback";
import Verify from "./pages/Verify";
import Name from "./pages/Name";
import ChoosePath from "./pages/ChoosePath";
import Setup from "./pages/Setup";
import Home from "./pages/Home";
import WordOfDay from "./pages/WordOfDay";
import Lesson from "./pages/Lesson";
import Stories from "./pages/Stories";
import Story from "./pages/Story";
import Games from "./pages/Games";
import FishingGame from "./games/FishingGame";
import MatchGame from "./games/MatchGame";
import ListenGame from "./games/ListenGame";
import Profile from "./pages/Profile";
import Videos from "./pages/Videos";
import Watch from "./pages/Watch";
import Legal from "./pages/Legal";
import NotFound from "./pages/NotFound";
import Settings from "./pages/Settings";

/** Signed in, verified, and named. Anything missing sends the learner to that step. */
function RequireUser({ children, ready = true }: { children: ReactNode; ready?: boolean }) {
  const { user } = useAppState();
  if (!user) return <Navigate to="/" replace />;
  if (ready && !user.guest && !user.verified) return <Navigate to="/verify" replace />;
  if (ready && !user.preferredName) return <Navigate to="/name" replace />;
  return <>{children}</>;
}
const Gate = ({ children }: { children: ReactNode }) => <RequireUser>{children}</RequireUser>;

export default function App() {
  useEffect(() => {
    validateSession();
  }, []);
  return (
    <BrowserRouter>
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
          <Route path="/videos" element={<Videos />} />
          <Route path="/videos/:id" element={<Watch />} />
          <Route path="/games" element={<Games />} />
          <Route path="/games/fishing" element={<FishingGame />} />
          <Route path="/games/match" element={<MatchGame />} />
          <Route path="/games/listen" element={<ListenGame />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/settings" element={<Settings />} />
        </Route>
        <Route path="/terms" element={<Legal kind="terms" />} />
        <Route path="/privacy" element={<Legal kind="privacy" />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </BrowserRouter>
  );
}
