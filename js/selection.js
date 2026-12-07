// Selecting a person (dim the map, load their collaborators) and clearing the selection.
import { DIMMED_MAP_OPACITY, HINT, SEARCH_ZOOM_PIXEL_RATIO } from "./settings.js";
import { page, state, viewer, viewport } from "./state.js";
import { draw } from "./draw.js";
import { clearDetails, showCollaboratorTable, showPersonInfo } from "./panel.js";

async function collaboratorsOf(nid) {
  if (!state.collaborationBuckets) return [];
  const bucketNumber = nid % state.collaborationBuckets;
  if (!state.loadedBuckets.has(bucketNumber)) {
    const response = await fetch(`collaborations/${bucketNumber}.json`);
    state.loadedBuckets.set(bucketNumber, response.ok ? await response.json() : {});
  }
  const entries = state.loadedBuckets.get(bucketNumber)[nid] || [];
  return entries.map(([name, collaboratorNid, px, py, together, titles]) =>
    ({ name, nid: collaboratorNid, px, py, together, titles }));
}

export async function selectPerson(personIndex, flyToPerson = false) {
  const people = state.people;
  if (flyToPerson) {
    const location = viewport().imageToViewportCoordinates(people.px[personIndex], people.py[personIndex]);
    viewport().zoomTo(viewport().imageToViewportZoom(SEARCH_ZOOM_PIXEL_RATIO), location);
    viewport().panTo(location);
  }
  const person = {
    nid: people.nid[personIndex], name: people.name[personIndex],
    px: people.px[personIndex], py: people.py[personIndex],
    collaborators: [], mostTogether: 1,
  };
  state.selected = person;
  state.activeCollaborator = -1;
  viewer.world.getItemAt(0)?.setOpacity(DIMMED_MAP_OPACITY);
  showPersonInfo(personIndex);
  clearDetails("Loading collaborators…");
  draw();

  const collaborators = await collaboratorsOf(person.nid);
  if (state.selected !== person) return;               // another person was picked while loading
  person.collaborators = collaborators;
  person.mostTogether = Math.max(1, ...collaborators.map(collaborator => collaborator.together));
  showCollaboratorTable();
  draw();
}

export function clearSelection() {
  state.selected = null;
  state.activeCollaborator = -1;
  viewer.world.getItemAt(0)?.setOpacity(1);
  page.search.value = "";
  page.results.replaceChildren();
  page.info.textContent = HINT;
  clearDetails();
  draw();
}