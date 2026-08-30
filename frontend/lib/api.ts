const configuredApiBase = import.meta.env.VITE_API_URL;
const browserApiBase =
  typeof window !== "undefined"
    ? `${window.location.protocol}//${window.location.hostname}:8000/api`
    : "http://localhost:8000/api";

// Prefer an explicitly configured API, but keep local/LAN demos working when
// Next.js is started from the frontend directory and cannot see the root .env.
const API_BASE = configuredApiBase || browserApiBase;

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: { "Content-Type": "application/json", ...(options?.headers || {}) },
    });
  } catch {
    throw new Error(
      `MCVEGA API is unreachable at ${API_BASE}. Start the backend on port 8000 and reload the page.`,
    );
  }
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `MCVEGA API error ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export { API_BASE };
