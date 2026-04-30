export const AVATAR_OPTIONS = Array.from({ length: 20 }, (_, i) => {
  const n = String(i + 1).padStart(2, "0");
  return `/avatars/avatar-${n}.svg`;
});

function normalizeLegacyAvatar(avatar) {
  if (!avatar || typeof avatar !== "string") return null;

  if (avatar.startsWith("/avatars/avatar-")) return avatar;
  if (avatar.includes("/avatars/avatar-")) {
    const m = avatar.match(/\/avatars\/avatar-(\d{2})\.svg/i);
    if (m) return `/avatars/avatar-${m[1]}.svg`;
  }

  const seedMatch = avatar.match(/seed=hr-avatar-(\d{2})/i);
  if (seedMatch) return `/avatars/avatar-${seedMatch[1]}.svg`;

  return null;
}

export function avatarBySeed(seed) {
  const s = String(seed || "guest");
  let hash = 0;
  for (let i = 0; i < s.length; i += 1) {
    hash = (hash * 31 + s.charCodeAt(i)) % 2147483647;
  }
  return AVATAR_OPTIONS[Math.abs(hash) % AVATAR_OPTIONS.length];
}

export function resolveAvatar(avatar, seed) {
  const normalized = normalizeLegacyAvatar(avatar);
  if (normalized) return normalized;
  return avatarBySeed(seed);
}
