// Entry point: load the site data and connect every event to its handler.
import { HINT } from "./settings.js";
import { page, state, viewer, viewport } from "./state.js";
import { draw } from "./draw.js";
import { pickClickedPerson, updateHover } from "./pointer.js";
import { pickFirstResult, showSearchResults } from "./search.js";
import { clearSelection, selectPerson } from "./selection.js";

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

function openLinkedPerson() {
  // map.html?person=<nid> opens with that person selected
  const linkedNid = Number(new URLSearchParams(location.search).get("person"));
  const personIndex = linkedNid ? state.people?.nid.indexOf(linkedNid) ?? -1 : -1;
  if (personIndex >= 0) selectPerson(personIndex, true);
}

function copyCurrentView() {
  // authoring helper: press V to copy the current view as a step's data-area
  const bounds = viewport().getBounds();
  const area = [bounds.x, bounds.y, bounds.width, bounds.height].map(value => value.toFixed(4)).join(",");
  navigator.clipboard?.writeText(area);
  console.log(`data-area="${area}"`);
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
document.addEventListener("keydown", event => {
  if (event.key === "Escape") clearSelection();
  else if (event.key.toLowerCase() === "v" && event.target !== page.search) copyCurrentView();
});

export const siteDataReady = loadSiteData();
siteDataReady.then(openLinkedPerson);