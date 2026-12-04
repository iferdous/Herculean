import type { Evaluation, Filing, Report } from "./model";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      ...init,
      headers: { Accept: "application/json", ...init?.headers },
      signal: AbortSignal.timeout(20000),
    });
  } catch (cause) {
    throw new Error("The local audit service is unavailable.", { cause });
  }
  if (!response.headers.get("Content-Type")?.includes("application/json")) {
    throw new Error("The local audit service is unavailable.", {
      cause: new Error(`HTTP ${response.status} returned a non-JSON response for ${path}.`),
    });
  }
  let result;
  try {
    result = await response.json();
  } catch (cause) {
    throw new Error("The local audit service returned an unreadable response.", { cause });
  }
  if (!response.ok) throw new Error(result.error?.message ?? "The audit request failed.");
  return result as T;
}

export const getFilings = () => request<{ items: Filing[] }>("/filings");
export const getEvaluation = () => request<Evaluation>("/eval");
export const auditFiling = (id: string, explain = false) =>
  request<Report>("/audit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ filing_id: id, explain }),
  });
export const auditUpload = (file: File) =>
  request<Report>("/audit", {
    method: "POST",
    headers: {
      "Content-Type": file.name.toLowerCase().endsWith(".zip") ? "application/zip" : "application/xml",
    },
    body: file,
  });

export const getHealth = () => request<{ paid_explainer_enabled: boolean }>("/health");
export const getSource = (id: string, line: number) =>
  request<{ lines: { line: number; text: string; truncated: boolean }[] }>(
    `/filings/${encodeURIComponent(id)}/source?line=${line}`,
  );
