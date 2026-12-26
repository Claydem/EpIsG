import {
  CATALOG,
  elevation,
  islandRadius,
  world,
  type Building,
} from './content.ts';
import type { WorldProfile } from './world.ts';
import type { VIPId } from './order.ts';

export const BOAT_LANDING = 12;
export const BOAT_DEPARTURE = 20;
export const BOAT_DURATION = 30;
export const FLIGHT_LANDING = 16;
export const FLIGHT_DEPARTURE = 21;
export const FLIGHT_DURATION = 33;
export interface BoatTrip {
  manifest?: { profileId: number | null; bookingId: number | null }[];
  id: number;
  pierId: number;
  elapsed: number;
  passengers: number;
  unloaded: number;
  cancelled: boolean;
}
export interface FlightTrip {
  id: number;
  airportId: number;
  vipId: VIPId;
  elapsed: number;
  landed: boolean;
  diverted: boolean;
}
export interface TransportState {
  boats: BoatTrip[];
  flights: FlightTrip[];
}
export const newTransport = (): TransportState => ({
  boats: [],
  flights: [],
});
export function buildingCenter(
  b: Building,
  profile: WorldProfile = 'legacy',
) {
  const offset = CATALOG[b.kind].size - 1;
  return {
    x: world(b.x, profile) + offset,
    z: world(b.z, profile) + offset,
  };
}
/** Radial sea approach keeps vessels outside the island's analytic coast. */
export function dockPosition(
  pier: Building,
  profile: WorldProfile = 'legacy',
) {
  const p = buildingCenter(pier, profile),
    angle = Math.atan2(p.z, p.x);
  const radius = islandRadius(angle, profile) + 2.3;
  return {
    x: Math.cos(angle) * radius,
    z: Math.sin(angle) * radius,
    angle,
  };
}
export function boatPose(
  pier: Building,
  elapsed: number,
  profile: WorldProfile = 'legacy',
) {
  const dock = dockPosition(pier, profile);
  const progress =
    elapsed < BOAT_LANDING
      ? 1 - Math.max(0, elapsed) / BOAT_LANDING
      : Math.max(0, elapsed - BOAT_DEPARTURE) /
        (BOAT_DURATION - BOAT_DEPARTURE);
  const radius = Math.hypot(dock.x, dock.z) + progress * 27;
  return {
    x: Math.cos(dock.angle) * radius,
    z: Math.sin(dock.angle) * radius,
    y: 0.16 + Math.sin(elapsed * 2.1) * 0.035,
    pitch: 0,
    heading:
      Math.PI / 2 - dock.angle + (elapsed < BOAT_DEPARTURE ? Math.PI : 0),
  };
}
/** Airfield geometry and aircraft share the same rotated runway coordinates. */
export function airfieldPoint(
  airport: Building,
  x: number,
  z: number,
  height = 0,
  profile: WorldProfile = 'legacy',
) {
  const p = buildingCenter(airport, profile),
    a = (airport.rotation * Math.PI) / 2;
  return {
    x: p.x + Math.cos(a) * x + Math.sin(a) * z,
    z: p.z - Math.sin(a) * x + Math.cos(a) * z,
    y: elevation(p.x, p.z, profile) + 0.24 + height,
  };
}
export function flightPose(
  airport: Building,
  elapsed: number,
  diverted = false,
  profile: WorldProfile = 'legacy',
) {
  let z: number, h: number;
  if (elapsed < 12) {
    const t = Math.max(0, elapsed) / 12;
    z = -44 + t * 42;
    h = (1 - t) ** 1.5 * 22;
  } else if (elapsed < FLIGHT_LANDING) {
    z = -2 + ((elapsed - 12) / 4) * 2.5;
    h = 0;
  } else if (elapsed < FLIGHT_DEPARTURE) {
    z = 0.5;
    h = 0;
  } else {
    const t =
      (elapsed - FLIGHT_DEPARTURE) / (FLIGHT_DURATION - FLIGHT_DEPARTURE);
    z = 0.5 + t * 48;
    h = Math.max(0, t - 0.08) ** 1.2 * 26;
  }
  if (diverted) h = Math.max(7, h);
  return {
    ...airfieldPoint(airport, -1.3, z, h, profile),
    heading: (airport.rotation * Math.PI) / 2,
    pitch: elapsed > FLIGHT_DEPARTURE ? -0.12 : elapsed < 12 ? 0.1 : 0,
  };
}
