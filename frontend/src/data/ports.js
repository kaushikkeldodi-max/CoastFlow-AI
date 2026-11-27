/**
 * Mumbai / JNPT Demo Region Ports
 * Matches seeded PostGIS port locations and berth capacities.
 */
export const MUMBAI_JNPT_CENTER = [18.9388, 72.895]

export const PORTS = [
  {
    id: 'jnpt',
    name: 'Jawaharlal Nehru Port (JNPT)',
    code: 'INNSA',
    lat: 18.9499,
    lon: 72.9512,
    total_berths: 16,
    available_berths: 4,
  },
  {
    id: 'mbpa',
    name: 'Mumbai Port (MbPA / Indira Dock)',
    code: 'INBOM',
    lat: 18.9388,
    lon: 72.8453,
    total_berths: 22,
    available_berths: 7,
  },
  {
    id: 'nsict',
    name: 'NSICT / DP World Nhava Sheva',
    code: 'NSICT',
    lat: 18.9545,
    lon: 72.948,
    total_berths: 4,
    available_berths: 1,
  },
  {
    id: 'bmct',
    name: 'BMCT (PSA Mumbai)',
    code: 'BMCT',
    lat: 18.932,
    lon: 72.956,
    total_berths: 6,
    available_berths: 2,
  },
]

