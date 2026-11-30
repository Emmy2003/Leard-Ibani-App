import { Link } from "react-router-dom";

/*
  DRAFT legal text for the demo. Have a lawyer review and adapt it (Nigeria Data Protection Act 2023)
  before launch. Replace the [bracketed] parts.
*/
type Kind = "terms" | "privacy";

export default function Legal({ kind }: { kind: Kind }) {
  return (
    <div className="legal">
      <Link to="/" className="btn btn-ghost btn-sm">Back</Link>
      <h1 className="display">{kind === "terms" ? "Terms of Use" : "Privacy Policy"}</h1>
      <p className="notice demo">Draft for review. This text is a starting point and is not legal advice.</p>
      {kind === "terms" ? (
        <>
          <h2 className="h3">1. About Learn Ibani</h2>
          <p>Learn Ibani is an app by Apex that teaches the Ibani language and the history of Bonny and Opobo/Nkoro. By creating an account or continuing as a guest you agree to these terms.</p>
          <h2 className="h3">2. Your account</h2>
          <p>Give accurate details and keep your password private. You are responsible for what happens on your account. We may lock an account after repeated wrong passwords to protect it.</p>
          <h2 className="h3">3. Using the app</h2>
          <p>Use Learn Ibani for learning. Do not try to break the app, guess other people's passwords, copy the lessons in bulk, or upload anything unlawful or harmful.</p>
          <h2 className="h3">4. Content and credit</h2>
          <p>Lessons, stories, recordings and pictures belong to Apex or to the people and organisations credited in the app. Ibani words and history shown in the app come from community speakers and credited sources, and may contain mistakes. Please use "Report a mistake" so we can fix them.</p>
          <h2 className="h3">5. Changes and contact</h2>
          <p>We may update the app and these terms. Questions: <a href="mailto:legal@learnibani.com">legal@learnibani.com</a>.</p>
        </>
      ) : (
        <>
          <p>Learn Ibani is run by [Apex legal name], [address], Nigeria. This policy follows the Nigeria Data Protection Act 2023. Data protection contact: [privacy email].</p>
          <h2 className="h3">What we collect</h2>
          <p>Your name, email and password (stored scrambled, never in plain text); the name you want to be called; your goal, level and daily time; your lessons, streak, coins, badges and game scores. Optional: phone, country, about me, and mistake reports you send. Automatic: your network address and the time of sign in attempts, deleted within 24 hours. If you choose Google, Facebook or LinkedIn we receive your name and email from them, never your password. Guests give us nothing: guest progress stays on your own device.</p>
          <h2 className="h3">Why, and our legal reasons</h2>
          <p>To run your account (contract), keep it safe from password guessing (our legitimate interest in security), and send optional reminder emails or use social sign in (your consent, which you can withdraw in Settings). We do not sell your data, show adverts, or make automated decisions about you.</p>
          <h2 className="h3">Children</h2>
          <p>If you are under 18, a parent or guardian must agree before you use Learn Ibani. We collect the minimum from young learners. Parents can ask to see or delete their child's data at any time.</p>
          <h2 className="h3">Who receives your data</h2>
          <p>Only companies that host the app, store the database and send email for us, under written agreements, and Google, Facebook or LinkedIn if you choose them. Some of them store data outside Nigeria. When that happens we make sure the data is protected as the Act requires. YouTube may set its own cookies when you watch a video.</p>
          <h2 className="h3">Cookies and storage</h2>
          <p>We use your browser's local storage to keep you signed in, remember your theme and save guest progress. It is essential to the app and is not used for advertising.</p>
          <h2 className="h3">How long we keep it</h2>
          <p>Your account and progress until you delete it, or after about 24 months without signing in (we email you first). Sign in codes last minutes. Reports about 24 months. Backups clear within about 35 days of deletion.</p>
          <h2 className="h3">Your rights</h2>
          <p>You can ask for a copy of your data, correct it, delete it, limit or object to its use, move it, or withdraw consent. In Settings you can download your data, edit your profile, choose reminders and delete your account yourself. For anything else write to [privacy email]. We reply within 30 days. You may complain to the Nigeria Data Protection Commission (ndpc.gov.ng).</p>
          <h2 className="h3">Security</h2>
          <p>Passwords and codes are stored scrambled, connections are encrypted, accounts lock after repeated wrong passwords, and sessions end after 12 hours. If your data is ever put at risk in a way that could harm you, we will tell you and the Commission as the law requires.</p>
          <h2 className="h3">Voice recordings</h2>
          <p>Recordings of speakers are used only with their signed consent, and can be withdrawn.</p>
        </>
      )}
    </div>
  );
}
