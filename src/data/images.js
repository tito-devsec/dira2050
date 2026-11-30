/*
 * Photos are free-licence Unsplash images, hot-linked for the prototype.
 * Swap them for Sauti 2050's own photography before launch (or self-host them).
 */
const u = (id, w = 1400) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&q=75`

export const img = {
  // places
  darCity: u('photo-1589177900326-900782f88a55'),
  darWaterfront: u('photo-1766730251071-fe1a835875db'),
  kilimanjaro: u('photo-1489392191049-fc10c97e64b6'),
  // youth
  gradPhone: u('photo-1643488422823-ca046d82123b'),
  womanLaptop: u('photo-1604933762021-54a5858c9832'),
  womanSofa: u('photo-1573496800440-5c9c48a8d0f0'),
  laptopMan: u('photo-1620829813573-7c9e1877706f'),
  proPhone: u('photo-1540302819037-abacaf0f1e1e'),
  youthPark: u('photo-1715275955429-5247b340cc0c'),
  youthBench: u('photo-1584365098838-50ccef838f4a'),
  groupLaptops: u('photo-1655720348590-c739c860beed'),
  groupCouchLaptop: u('photo-1655720357872-ce227e4164ba', 2000),
  // sectors
  grainHands: u('photo-1710149484964-d966b771c204'),
  bananas: u('photo-1615884764168-3b5d41db1f9f'),
  dhow: u('photo-1620896712848-d05411ec91ec'),
  fishBeach: u('photo-1694100259187-6fad063781ae'),
  footballer: u('photo-1751394210161-fb7e64c0ea1a'),
  soccerMatch: u('photo-1722978687695-212eecfa4cbe'),
  drummer: u('photo-1751708692623-44fe44b6bcff'),
  solarRural: u('photo-1753881110611-00755160afd2'),
}

export const thumb = (src, w = 520) => src.replace(/w=\d+/, `w=${w}`)
