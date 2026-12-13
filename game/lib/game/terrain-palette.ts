type RGB = [number,number,number];
const smooth=(a:number,b:number,x:number)=>{const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t);};
const mix=(a:RGB,b:RGB,t:number):RGB=>a.map((v,i)=>v+(b[i]-v)*t) as RGB;
const hash=(x:number,z:number)=>{const n=Math.sin(x*127.1+z*311.7)*43758.5453;return n-Math.floor(n);};
const noise=(x:number,z:number)=>{const ix=Math.floor(x),iz=Math.floor(z),u=smooth(0,1,x-ix),v=smooth(0,1,z-iz);return (hash(ix,iz)*(1-u)+hash(ix+1,iz)*u)*(1-v)+(hash(ix,iz+1)*(1-u)+hash(ix+1,iz+1)*u)*v;};

/** World-space colour variation keeps the beach narrow as land is reclaimed. RGB is sRGB. */
export function terrainTint(x:number,z:number,height:number,shoreDistance:number):RGB {
  const broad=noise(x*.11,z*.11),mid=noise(x*.34+17.3,z*.34-9.1),detail=noise(x*.95,z*.95);
  const meadow=mix([.24,.50,.27],[.50,.73,.33],broad*.65+mid*.25+detail*.1);
  // Subtle warm sunlit patches on elevated gentle slopes
  const grass=mix(meadow,[.58,.77,.37],smooth(.9,2.6,height)*mid*.38);
  const cliff=mix([.55,.54,.46],[.70,.67,.57],broad*.6+detail*.4);
  const stone=mix(grass,cliff,smooth(2.6,4.4,height)*.78);
  // Sunlit Caribbean ivory-gold dry beach transitioning to wet golden sand near waterline
  const sand=mix([.74,.62,.42],[.95,.89,.70],smooth(.15,1.8,shoreDistance)*(0.88+detail*.12));
  // A cell is two world units wide: sand belongs to the outer row only.
  return mix(sand,stone,smooth(1.15,2.05,shoreDistance));
}
