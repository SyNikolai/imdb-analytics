// Every tunable number of the viewer in one place.

export const OPENSEADRAGON_IMAGES = "https://cdn.jsdelivr.net/npm/openseadragon@4.1/build/openseadragon/images/";
export const MAX_VISIBLE_LABELS = 10;          // names shown when nobody is selected: the most connected in view
export const MAX_ZOOM_PIXEL_RATIO = 64;        // how far you can zoom: screen pixels per map pixel
export const SEARCH_ZOOM_PIXEL_RATIO = 1;      // zoom level when jumping to a searched person
export const MAX_SEARCH_RESULTS = 8;
export const PICK_RADIUS_SCREEN_PIXELS = 25;   // how close the pointer must be to pick a person
export const DIMMED_MAP_OPACITY = 0.1;         // map opacity while someone is selected
export const STRONGEST_LIGHTNESS = 30;         // % lightness of the pair with the most shared projects (deep red)
export const WEAKEST_LIGHTNESS = 88;           // % lightness of a single shared project (almost white)
export const HINT = "Scroll to zoom, drag to pan, click a person or a name to see their collaborators.";