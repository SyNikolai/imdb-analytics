// The page elements, the map viewer, and what is currently shown: shared by every module.
import { MAX_ZOOM_PIXEL_RATIO, OPENSEADRAGON_IMAGES } from "./settings.js";

const byId = id => document.getElementById(id);

export const page = {
  search: byId("search"), results: byId("results"), info: byId("info"),
  legend: byId("legend"), legendStrongest: byId("legend-strongest"),
  projects: byId("projects"), collaborators: byId("collaborators"), overlay: byId("overlay"),
};

OpenSeadragon.setImageFormatsSupported({ webp: true });
export const viewer = OpenSeadragon({
  id: "map",
  tileSources: "tiles.dzi",
  showNavigator: true,
  navigatorPosition: "BOTTOM_RIGHT",
  navigationControlAnchor: OpenSeadragon.ControlAnchor.TOP_RIGHT,
  maxZoomPixelRatio: MAX_ZOOM_PIXEL_RATIO,
  homeFillsViewer: true,          // open with the map filling the whole view, not letterboxed inside it
  minZoomImageRatio: 1,           // the opening view is also the furthest you can zoom out
  visibilityRatio: 1,             // the map always covers the view: no panning past its edges
  constrainDuringPan: true,       // apply that while dragging too, not only after letting go
  gestureSettingsMouse: { clickToZoom: false },
  prefixUrl: OPENSEADRAGON_IMAGES,
});

export const viewport = () => viewer.viewport;

export const state = {
  people: null,               // people.json: { name, nid, titles, px, py } as columns, most connected first
  collaborationBuckets: 0,    // number of collaboration files, from map_info.json
  loadedBuckets: new Map(),   // bucket number → { nid: [collaborator entries] }
  selected: null,             // { nid, name, px, py, collaborators, mostTogether }
  activeCollaborator: -1,     // index of the collaborator whose shared projects are shown
  hoveredPerson: -1,          // index in people of the person under the pointer
};