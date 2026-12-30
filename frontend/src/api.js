// All calls to the backend.

async function call(path, method = "GET", body) {
  const response = await fetch("/api" + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    const error = new Error("The server could not answer. Please try again.");
    error.status = response.status;
    throw error;
  }
  return response.json();
}

export const getCatalogue = () => call("/catalogue");
export const getCourses = () => call("/courses");
export const getProfile = (id) => call(`/profiles/${id}`);
export const saveProfile = (data, id) => (id ? call(`/profiles/${id}`, "PUT", data) : call("/profiles", "POST", data));
export const getRecommendations = (id) => call(`/profiles/${id}/recommendations`);
export const getPath = (id, goal) => call(`/profiles/${id}/path` + (goal ? `?goal=${goal}` : ""));
export const setCompleted = (id, course, done) =>
  call(`/profiles/${id}/completed/${course}`, done ? "PUT" : "DELETE");
