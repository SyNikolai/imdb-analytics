// The search box: matching names as you type; Enter or a click picks one.
import { MAX_SEARCH_RESULTS } from "./settings.js";
import { page, state } from "./state.js";
import { htmlElement } from "./panel.js";
import { selectPerson } from "./selection.js";

function chooseSearchResult(personIndex) {
  page.search.value = "";                              // ready for the next search
  page.results.replaceChildren();
  selectPerson(personIndex, true);
}

export function showSearchResults() {
  page.results.replaceChildren();
  const people = state.people;
  const searchText = page.search.value.trim().toLowerCase();
  if (!people || searchText.length < 2) return;
  let matchCount = 0;
  for (let personIndex = 0; personIndex < people.name.length && matchCount < MAX_SEARCH_RESULTS; personIndex++) {
    if (!people.searchName[personIndex].includes(searchText)) continue;
    const row = htmlElement("div", `${people.name[personIndex]} (${people.titles[personIndex]} titles)`);
    row.addEventListener("click", () => chooseSearchResult(personIndex));
    page.results.append(row);
    matchCount++;
  }
  if (matchCount === 0) page.results.append(htmlElement("div", "No one found", "empty"));
}

export function pickFirstResult() {
  page.results.querySelector("div:not(.empty)")?.click();
}