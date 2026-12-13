/** Matches the placed pavilion: jade walls, burgundy canopy and a gold roulette crest. */
export function CasinoArt({ className = '' }: { className?: string }) {
  return <svg className={`building-art ${className}`} viewBox="0 0 160 128" aria-hidden="true" focusable="false">
    <path d="m8 97 70-32 75 30-66 28Z" fill="#e5dcc4" />
    <path d="M22 91V43l67-21 48 20v51l-52 21Z" fill="#284f4b" />
    <path d="m85 64 52-22v51l-52 21Z" fill="#203e3d" />
    <path d="m18 43 69-25 55 22-57 25Z" fill="#e5dcc4" />
    <path d="m18 43 67 22 57-25v6l-57 25-67-22Z" fill="#cba65d" />
    <path d="m27 41 60-18 44 17-46 20Z" fill="#284f4b" />
    <path d="M47 61v36l23 8V69Z" fill="#28404b" stroke="#cba65d" strokeWidth="2" />
    <path d="m59 66 0 35M31 53v39m46-24v37" stroke="#e5dcc4" strokeWidth="3" />
    <path d="m34 67 40 14 9-7-37-14Z" fill="#8a4145" />
    <path d="m34 67 40 14v5L34 72Z" fill="#cba65d" />
    <path d="m47 98 23 8-13 7-23-9Z" fill="#8a4145" />
    <path d="m96 72 10-4v21l-10 4Zm21-10 10-4v22l-10 4Z" fill="#28404b" stroke="#cba65d" />
    <g transform="translate(63 37) rotate(-12)">
      <circle r="17" fill="#cba65d" /><circle r="13" fill="#284f4b" />
      {[0,1,2,3,4,5,6,7].map(i=><path key={i} d="m-3-12 6 0-1 6-2 0Z" fill={i%2?'#8a4145':'#e5dcc4'} transform={`rotate(${i*45})`} />)}
      <circle r="3" fill="#cba65d" />
    </g>
    <ellipse cx="25" cy="96" rx="5" ry="3" fill="#cba65d"/><circle cx="25" cy="88" r="7" fill="#284f4b"/>
    <ellipse cx="81" cy="114" rx="5" ry="3" fill="#cba65d"/><circle cx="81" cy="106" r="7" fill="#284f4b"/>
  </svg>;
}
