export async function accountRequest(action, { body, signal } = {}) {
  let response;
  try {
    response = await fetch(`/auth/${action}`, {
      method: action === "session" ? "GET" : "POST",
      signal,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Couldn’t reach the account service. Try again.");
  }

  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    throw new Error([401, 403, 409, 422].includes(response.status)
      ? (typeof detail === "string" ? detail : "Check your details and try again.")
      : "Couldn’t reach the account service. Try again.");
  }
  if (!data || !("user" in data)) throw new Error("Couldn’t load your account. Try again.");
  return data.user;
}
