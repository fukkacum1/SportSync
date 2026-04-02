const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

type RequestOptions = RequestInit & {
  token?: string | null;
};

type FastApiValidationIssue = {
  loc?: Array<string | number>;
  msg?: string;
  type?: string;
};

function extractErrorMessage(errorData: unknown): string {
  if (
    typeof errorData === "object" &&
    errorData !== null &&
    "detail" in errorData
  ) {
    const detail = (errorData as { detail?: unknown }).detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => {
          const issue = item as FastApiValidationIssue;
          const location = Array.isArray(issue.loc)
            ? issue.loc.join(" -> ")
            : "field";
          const message = issue.msg ?? "Некорректное значение";
          return `${location}: ${message}`;
        })
        .join("; ");

      if (messages) {
        return messages;
      }
    }
  }

  return "Что-то пошло не так";
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const { token, headers, ...restOptions } = options;

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...restOptions,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let message = "Что-то пошло не так";

    try {
      const errorData = await response.json();
      message = extractErrorMessage(errorData);
    } catch {
      message = response.statusText || message;
    }

    throw new Error(message);
  }

  return response.json() as Promise<T>;
}
