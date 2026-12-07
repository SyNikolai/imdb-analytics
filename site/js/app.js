// Entry point: load the site data and connect every event to its handler.
import { HINT } from "./settings.js";
import { page, state, viewer } from "./state.js";
import { draw } from "./draw.js";
import { pickClickedPerson, updateHover } from "./pointer.js";
import { pickFirstResult, showSearchResults } from "./search.js";
import { clearSelection } from "./selection.js";

async function loadSiteData() {
  try {
    const [peopleResponse, mapInfoResponse] = await Promise.all([fetch("people.json"), fetch("map_info.json")]);
    if (!peopleResponse.ok) throw new Error(peopleResponse.statusText);
    state.people = await peopleResponse.json();
    state.people.searchName = state.people.name.map(name => name.toLowerCase());
    if (mapInfoResponse.ok) state.collaborationBuckets = (await mapInfoResponse.json()).collaboration_buckets;
    page.search.disabled = false;
    page.info.textContent = HINT;
    draw();
  } catch {
    page.info.textContent = "Could not load the site data.";
  }
}

viewer.addHandler("update-viewport", draw);           // keep names and lines attached while zooming/panning
viewer.addHandler("canvas-click", pickClickedPerson);
new OpenSeadragon.MouseTracker({
  element: viewer.container,
  moveHandler: event => updateHover(event.position),
  leaveHandler: () => updateHover(null),
});
page.search.addEventListener("input", showSearchResults);
page.search.addEventListener("keydown", event => { if (event.key === "Enter") pickFirstResult(); });
document.addEventListener("keydown", event => { if (event.key === "Escape") clearSelection(); });
loadSiteData();