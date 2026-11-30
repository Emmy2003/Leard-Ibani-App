import { User } from "../api";

export const AVATAR_COLORS = ["#093e70", "#20854a", "#7a3e9d", "#b5472e", "#0f7c8a", "#8a5a00"];

export default function Avatar({ user, size = 48 }: { user: User | null; size?: number }) {
  const name = user?.preferredName || user?.name || "?";
  const initial = name.trim().charAt(0).toUpperCase();
  if (user?.avatar && /^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(user.avatar)) {
    return <img className="avatar" src={user.avatar} alt="" width={size} height={size} style={{ width: size, height: size }} />;
  }
  return (
    <span
      className="avatar"
      aria-hidden="true"
      style={{ width: size, height: size, background: user?.avatarColor || AVATAR_COLORS[0], fontSize: size * 0.42 }}
    >
      {initial}
    </span>
  );
}
