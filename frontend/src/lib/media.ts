export const historyLimit = 20;
export type Media = {
  url: string;
  filename: string;
  type: string;
  index: number;
  thumbnail_url?: string;
};
export type Entry = {
  id: number;
  sourceUrl: string;
  urls?: string[];
  items: Media[];
  date: string;
  timestamp: string;
};
export function readHistory(): Entry[] {
  try {
    const entries = JSON.parse(
      localStorage.getItem("gallerydl_history") || "[]",
    );
    return Array.isArray(entries)
      ? entries.filter((entry) => Array.isArray(entry?.items))
      : [];
  } catch {
    return [];
  }
}
export async function post<T>(route: string, body: unknown): Promise<T> {
  const response = await fetch("/api/" + route, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok || !data.success)
    throw new Error(data.detail || data.errors?.join("\n") || "Request failed");
  return data;
}
export function download(items: Media[], format: string) {
  const text =
    format === "json"
      ? JSON.stringify(items, null, 2)
      : format === "m3u"
        ? "#EXTM3U\n" +
          items
            .map((item) => "#EXTINF:-1," + item.filename + "\n" + item.url)
            .join("\n")
        : items.map((item) => item.url).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([text], {
      type:
        format === "json"
          ? "application/json"
          : format === "m3u"
            ? "audio/x-mpegurl"
            : "text/plain",
    }),
  );
  a.download = "extracted_links." + format;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
export const duration = matchMedia("(prefers-reduced-motion: reduce)").matches
  ? 0
  : 180;
