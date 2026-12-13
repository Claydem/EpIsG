import type { BuildingKind } from '@/lib/game/content';

/** Compact drawn symbols share the colours and silhouettes of the native 3D models. */
export function StarterArt({kind,className=''}:{kind:BuildingKind;className?:string}) {
  return <svg className={`building-art ${className}`} viewBox="0 0 128 128" aria-hidden="true">
    <path d="M12 84 64 58 117 85 65 113Z" fill="#9d7956"/><path d="M12 84v7l53 28 52-28v-6l-52 28Z" fill="#70533d"/>
    {kind==='lemonade'?<>
      <path d="M29 57 77 47 98 60v33l-48 11-21-13Z" fill="#cfb34e"/><path d="m50 72 48-12v33l-48 11Z" fill="#b6953e"/>
      <path d="M31 30v58M90 31v52" stroke="#79563b" strokeWidth="5"/><path d="m22 29 51-12 35 20-55 13Z" fill="#e8ce6b"/><path d="m31 26 29 21m-10-25 29 20m-9-24 29 21" stroke="#f3e8c6" strokeWidth="9"/>
      <path d="m53 64 38-9v7l-38 9Z" fill="#f0e2bf"/><rect x="58" y="46" width="11" height="17" rx="3" fill="#ddb14c"/><circle cx="63" cy="51" r="4" fill="#f4de78"/>
    </>:kind==='ringToss'?<>
      <path d="m24 42 63-16 19 13v26L44 82 24 70Z" fill="#ae6253"/><path d="m29 48 59-15v25L29 73Z" fill="#dfc590"/>
      {[42,61,80].map((x,i)=><g key={x}><path d={`M${x} ${71-i*5}v-15`} stroke="#695441" strokeWidth="5"/><ellipse cx={x} cy={76-i*5} rx="9" ry="4" fill="none" stroke="#edcf7b" strokeWidth="3"/></g>)}
      <ellipse cx="62" cy="98" rx="11" ry="5" fill="none" stroke="#e9d6ab" strokeWidth="3"/>
    </>:kind==='miniGolf'?<>
      <path d="m19 83 46-23 46 24-46 24Z" fill="#618953" stroke="#d8ca9e" strokeWidth="4"/><ellipse cx="76" cy="82" rx="5" ry="2.5" fill="#294934"/>
      <path d="M76 82V25" stroke="#e5daba" strokeWidth="3"/><path d="m78 26 26 8-26 9Z" fill="#ae6253"/><path d="m44 79 15-7 12 7-15 7Z" fill="#ac8860"/><circle cx="43" cy="94" r="3" fill="#eee8d4"/>
    </>:<>
      <path d="M21 78V52m21 37V62m22 36V72m22 17V61m22 17V51M21 54l43 23 44-24" fill="none" stroke="#d2be94" strokeWidth="5"/>
      <path d="M64 88V55" stroke="#435b60" strokeWidth="6"/><path d="m57 55 25-19" stroke="#435b60" strokeWidth="12"/><ellipse cx="83" cy="35" rx="5" ry="7" transform="rotate(45 83 35)" fill="#9aaeb0"/>
    </>}
  </svg>;
}
