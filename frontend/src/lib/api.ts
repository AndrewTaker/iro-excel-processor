export const API_BASE = "http://localhost:8000/api";

export async function fetchAPI(endpoint: string, options: RequestInit = {}) {
  const res = await fetch(`${API_BASE}${endpoint}`, options);
  if (!res.ok) {
    throw new Error(await res.text());
  }
  return res.json();
}
