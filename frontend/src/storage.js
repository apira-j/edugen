// The browser keeps a copy of the profile. Free hosting erases the database at each restart,
// so without this copy a streak would be lost.

import * as api from "./api.js";

const KEY = "edugen";

export function keepCopy(profile, demo = false) {
  try {
    localStorage.setItem(KEY, JSON.stringify({ ...profile, demo }));
  } catch {
    // Private browsing: the profile is lost when the page closes.
  }
}

export function forget() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    // Nothing was kept.
  }
}

export const isDemo = () => Boolean(readCopy()?.demo);

function readCopy() {
  try {
    return JSON.parse(localStorage.getItem(KEY));
  } catch {
    return null;
  }
}

export async function loadProfile() {
  const copy = readCopy();
  if (!copy) return null;
  try {
    return await api.getProfile(copy.id);
  } catch (problem) {
    if (problem.status !== 404) throw problem;
  }
  const { interests, known, goal, about, completed, days } = copy;
  return api.createProfile({ interests, known, goal, about, completed, days }).catch((problem) => {
    if (problem.status === 422) return null; // the copy no longer fits the catalogue: start again
    throw problem;
  });
}
