/** Original linework seals: readable at button size, independent of system fonts. */
export function RitualSeal({ index }: { index: number }) {
  return <svg className="ritual-seal" viewBox="0 0 64 64" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <circle cx="32" cy="32" r="27" opacity=".3"/>
    {index === 0 ? <>
      <path d="M10 32Q32 10 54 32Q32 54 10 32ZM32 9V17M32 47V55M15 14L21 20M49 14L43 20M15 50L21 44M49 50L43 44"/>
      <circle cx="32" cy="32" r="8"/><path d="M32 25V39M27 32H37"/>
    </> : index === 1 ? <>
      <path d="M32 52V24M20 11V23L32 32L44 23V11M12 18L20 23M52 18L44 23M22 36L32 45L42 36M27 14L32 7L37 14Z"/>
      <circle cx="32" cy="25" r="4"/>
    </> : <>
      <path d="M35 10A17 17 0 1 0 47 35A15 15 0 0 1 35 10ZM12 47Q19 40 26 47T40 47T54 47M20 54Q26 48 32 54T44 54"/>
      <path d="M43 15V29M36 22H50M38 17L48 27M48 17L38 27"/>
    </>}
  </svg>;
}
